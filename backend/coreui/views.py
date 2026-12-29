"""Tenant-scoped Core UI endpoints for catalogs, water, reminders and Studio."""

from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from farms.models import Crop, Farm, Field, PlanTemplate
from rotation.algorithms.catalog import seed
from rotation.engine import GUIDANCE
from rotation.models import RotationRun
from rotation.views import forecast_response, linked_snapshot

from .models import AlertAcknowledgement, PushSubscription, SavedPlan, WaterEvent, WaterSettings
from .notifications import allowed_endpoint, ready
from .water import irrigation, turns


def owned_field(user, pk):
    return get_object_or_404(Field.objects.select_related("farm"), pk=pk, farm__owner=user)


def local_now(field):
    return datetime.now(ZoneInfo(field.farm.timezone))


class CatalogView(APIView):
    @extend_schema(operation_id="catalog_list", responses=dict)
    def get(self, request):
        items = list(Crop.objects.order_by("slug").values_list("catalog", flat=True))
        return Response({"items": items, "water_tiers": seed("water-tiers"), "source": "AgroShift Android crop tables",
                         "expert_guidance": GUIDANCE})


class CropDetail(APIView):
    @extend_schema(operation_id="catalog_crop_detail", responses=dict)
    def get(self, request, slug):
        selected = get_object_or_404(Crop, slug=slug)
        return Response({"item": selected.catalog, "expert_guidance": GUIDANCE, "source": "AgroShift Android crop tables"})


class TemplateView(APIView):
    @extend_schema(responses=dict)
    def get(self, request):
        return Response({"items": list(PlanTemplate.objects.order_by("key").values("key", "cycle_years", "steps")),
                         "source": "AgroShift Android rotation templates", "expert_guidance": GUIDANCE})


class DashboardView(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = owned_field(request.user, pk)
        now = local_now(field)
        snapshot = linked_snapshot(field, "open_meteo")
        weather = {"source": "Open-Meteo", "status": "unavailable", "days": [], "current": None}
        if snapshot:
            forecast = [row for row in snapshot.payload.get("days", []) if row["date"] >= now.date().isoformat()][:7]
            weather.update({
                "status": "stale" if snapshot.expires_at <= timezone.now() else "ready",
                "days": forecast, "current": snapshot.payload.get("current"), "fetched_at": snapshot.fetched_at,
            })
        history = linked_snapshot(field, "nasa_power")
        if history and history.expires_at <= timezone.now():
            history = None
        runs = RotationRun.objects.filter(field=field, baseline__isnull=True, state__in=["ready", "partial"])
        latest = runs.filter(historical_snapshot=history, historical_snapshot__expires_at__gt=timezone.now()).order_by(
            "-created_at",
        ).first()
        return Response({
            "field": {"id": field.pk, "farm": field.farm.name, "name": field.name, "timezone": field.farm.timezone},
            "local_date": now.date(), "season": "kharif" if 5 <= now.month <= 10 else "rabi",
            "forecast": weather, "latest_rotation_run": latest.pk if latest else None, "expert_guidance": GUIDANCE,
        })


class SearchInput(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=80)


class SearchView(APIView):
    @extend_schema(parameters=[SearchInput], responses=dict)
    def get(self, request):
        query = SearchInput(data=request.query_params)
        query.is_valid(raise_exception=True)
        term = query.validated_data["q"]
        farms = Farm.objects.filter(owner=request.user, name__icontains=term).order_by("name")[:6]
        fields = Field.objects.filter(farm__owner=request.user).filter(
            Q(name__icontains=term) | Q(farm__name__icontains=term),
        ).order_by("name")[:8]
        crops = Crop.objects.filter(slug__icontains=term).order_by("slug")[:8]
        return Response({"results": [
            *({"kind": "farm", "id": farm.pk, "label": farm.name} for farm in farms),
            *({"kind": "field", "id": field.pk, "farm": field.farm_id, "label": field.name} for field in fields),
            *({"kind": "crop", "id": crop.slug, "label": crop.slug} for crop in crops),
        ]})


class SavedInput(serializers.Serializer):
    run_id = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=["current", "water_saver", "soil_builder"])
    favorite = serializers.BooleanField(default=True)


class FavoriteInput(serializers.Serializer):
    favorite = serializers.BooleanField()


def saved_option(run, kind):
    return next((row for row in run.results.get("variants", []) if row["kind"] == kind and row.get("crops")), None)


def serialize_saved(row):
    from rotation.views import archive_reason
    option = saved_option(row.run, row.kind)
    return {"archive_reason": archive_reason(row.run), "id": row.pk, "run_id": row.run_id, "kind": row.kind, "favorite": row.favorite,
            "created_at": row.created_at, "option": {key: option.get(key) for key in (
                "crops", "score", "cycle_water_demand_mm", "subscores", "constraint_violations", "steps",
            )} if option else None}


class SavedPlans(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = owned_field(request.user, pk)
        rows = SavedPlan.objects.filter(field=field).select_related("run").order_by("-created_at")[:50]
        return Response({"items": [serialize_saved(row) for row in rows], "expert_guidance": GUIDANCE})

    @extend_schema(request=SavedInput, responses={201: dict})
    def post(self, request, pk):
        field = owned_field(request.user, pk)
        values = SavedInput(data=request.data)
        values.is_valid(raise_exception=True)
        chosen = values.validated_data
        run = get_object_or_404(RotationRun, pk=chosen["run_id"], field=field, state__in=["ready", "partial"])
        if saved_option(run, chosen["kind"]) is None:
            raise serializers.ValidationError({"kind": "This variant has no saved sequence."})
        row, created = SavedPlan.objects.update_or_create(field=field, run=run, kind=chosen["kind"],
                                                         defaults={"favorite": chosen["favorite"]})
        return Response(serialize_saved(row), status=201 if created else 200)


class SavedPlanDetail(APIView):
    @extend_schema(request=FavoriteInput, responses=dict)
    def patch(self, request, pk):
        row = get_object_or_404(SavedPlan.objects.select_related("run"), pk=pk, field__farm__owner=request.user)
        values = FavoriteInput(data=request.data)
        values.is_valid(raise_exception=True)
        row.favorite = values.validated_data["favorite"]
        row.save(update_fields=["favorite"])
        return Response(serialize_saved(row))

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        get_object_or_404(SavedPlan, pk=pk, field__farm__owner=request.user).delete()
        return Response(status=204)


class AcknowledgeAlert(APIView):
    @extend_schema(request=None, responses=dict)
    def post(self, request, pk, alert_id):
        field = owned_field(request.user, pk)
        if not any(str(row["id"]) == str(alert_id) for row in forecast_response(field)["items"]):
            return Response({"code": "forecast_alert_no_longer_active"}, status=404)
        item, _ = AlertAcknowledgement.objects.get_or_create(pk=alert_id, defaults={"field": field})
        return Response({"id": item.pk, "acknowledged": True})


class WaterInput(serializers.ModelSerializer):
    soil = serializers.ChoiceField(choices=["unknown", "sandy", "loam", "clay", "silt"], required=False)
    weekday = serializers.IntegerField(min_value=0, max_value=6, allow_null=True, required=False)
    start = serializers.TimeField(allow_null=True, required=False)
    duration_min = serializers.IntegerField(min_value=1, max_value=1440, required=False)
    reminder_min = serializers.IntegerField(min_value=0, max_value=1440, required=False)

    class Meta:
        model = WaterSettings
        fields = ["soil", "weekday", "start", "duration_min", "reminder_min"]

    def validate(self, values):
        weekday = values.get("weekday", self.instance.weekday)
        start = values.get("start", self.instance.start)
        if (weekday is None) != (start is None):
            raise serializers.ValidationError("Provide both a weekday and a start time, or clear both.")
        if start and (start.second or start.microsecond):
            raise serializers.ValidationError({"start": "Choose a time to the minute."})
        return values


def water_response(field, settings_row):
    now = local_now(field)
    settings_data = WaterInput(settings_row).data
    turn = (
        turns(now, settings_row.weekday, settings_row.start, settings_row.duration_min, settings_row.reminder_min)
        if settings_row.weekday is not None and settings_row.start and field.water_access in ("canal", "both") else None
    )
    last = WaterEvent.objects.filter(field=field).order_by("-watered_on").first()
    return {**settings_data, "turn": turn, "timezone": field.farm.timezone, "water_access": field.water_access,
            "last_watered": last.watered_on if last else None, "today": now.date()}


class FieldWater(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = owned_field(request.user, pk)
        water = WaterSettings.objects.filter(field=field).first() or WaterSettings(field=field)
        return Response(water_response(field, water))

    @extend_schema(request=WaterInput, responses=dict)
    def patch(self, request, pk):
        field = owned_field(request.user, pk)
        with transaction.atomic():
            instance, _ = WaterSettings.objects.select_for_update().get_or_create(field=field)
            values = WaterInput(instance, data=request.data, partial=True)
            values.is_valid(raise_exception=True)
            water = values.save()
        return Response(water_response(field, water))


class WaterEventInput(serializers.Serializer):
    watered_on = serializers.DateField()


class WaterEvents(APIView):
    @extend_schema(request=WaterEventInput, responses={201: dict})
    def post(self, request, pk):
        field = owned_field(request.user, pk)
        values = WaterEventInput(data=request.data)
        values.is_valid(raise_exception=True)
        day = values.validated_data["watered_on"]
        if day > local_now(field).date():
            raise serializers.ValidationError({"watered_on": "Enter a date through today."})
        event, created = WaterEvent.objects.get_or_create(field=field, watered_on=day)
        return Response({"id": event.pk, "watered_on": event.watered_on}, status=201 if created else 200)


class IrrigationView(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = owned_field(request.user, pk)
        water = WaterSettings.objects.filter(field=field).first() or WaterSettings(field=field)
        last = WaterEvent.objects.filter(field=field).order_by("-watered_on").first()
        forecast = linked_snapshot(field, "open_meteo")
        valid = forecast is not None and forecast.expires_at > timezone.now()
        daily = forecast.payload.get("days", []) if valid else []
        result = irrigation(daily, last.watered_on if last else None, local_now(field).date(), field.water_access, water.soil)
        history = linked_snapshot(field, "nasa_power")
        context = None
        if history and history.expires_at > timezone.now():
            h = history.payload
            month = str(local_now(field).month)
            from rotation.algorithms.periods import for_archive
            profile = for_archive(h, [field.latitude, field.longitude]).get("profile", {}).get(month)
            if profile:
                context = {"source": "NASA POWER", "confidence": h["confidence"], "month": month,
                           "rain_mm": profile["rain_mm"], "et0_mm": profile["et0_mm"],
                           "date_start": h["date_start"], "date_end": h["date_end"]}
        return Response({**result, "historical_context": context, "fetched_at": forecast.fetched_at if forecast else None,
                         "weather_status": "ready" if valid else "stale" if forecast else "unavailable",
                         "expert_guidance": GUIDANCE,
                         "model_note": "Simple soil-water estimate using reference ET and no crop coefficient. Check field moisture."})


class PushInput(serializers.Serializer):
    endpoint = serializers.URLField(max_length=2048)
    keys = serializers.DictField(child=serializers.RegexField(regex=r"^[A-Za-z0-9_-]{16,180}$"), allow_empty=False)

    def validate_endpoint(self, endpoint):
        if not allowed_endpoint(endpoint):
            raise serializers.ValidationError("This browser push service is unsupported.")
        return endpoint

    def validate_keys(self, keys):
        if set(keys) != {"p256dh", "auth"}:
            raise serializers.ValidationError("Browser push keys are required.")
        return keys


class PushSubscriptions(APIView):
    @extend_schema(responses=dict)
    def get(self, request):
        return Response({"available": ready(), "public_key": settings.WEB_PUSH_PUBLIC_KEY if ready() else None})

    @extend_schema(request=PushInput, responses={201: dict})
    def post(self, request):
        if not ready():
            return Response({"code": "push_unconfigured"}, status=503)
        body = PushInput(data=request.data)
        body.is_valid(raise_exception=True)
        values = body.validated_data
        with transaction.atomic():
            row, _ = PushSubscription.objects.select_for_update().get_or_create(
                endpoint=values["endpoint"], defaults={"user": request.user, "keys": values["keys"]},
            )
            if row.user_id != request.user.pk:
                return Response({"code": "subscription_already_in_use"}, status=409)
            row.keys = values["keys"]
            row.save(update_fields=["keys"])
        return Response({"id": row.pk}, status=201)


class PushSubscriptionDetail(APIView):
    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        get_object_or_404(PushSubscription, pk=pk, user=request.user).delete()
        return Response(status=204)
