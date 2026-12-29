"""HTTP contracts for tenant-scoped runs, scenarios and alert reasoning."""

from datetime import datetime, timedelta
from math import isfinite
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from climate.jobs import field_location, local_end_year, matches_point, snapshot_key
from climate.models import DatasetLink
from farms.models import Field

from .algorithms.alert_tree import VERSION, forecast_alerts, rules, structure
from .algorithms.catalog import crops
from .algorithms.knn import observation_quality
from .engine import GUIDANCE
from .jobs import enqueue
from .models import RotationRun
from .serializers import ComparisonInput


class RunInput(serializers.Serializer):
    current = serializers.ListField(child=serializers.SlugField(max_length=50), max_length=8, required=False)
    previous_crop = serializers.SlugField(max_length=50, required=False, allow_null=True)
    priorities = serializers.ListField(child=serializers.ChoiceField(choices=["water", "soil", "erosion", "pest", "income"]),
                                       max_length=5, required=False, default=list)
    start_season = serializers.ChoiceField(choices=["kharif", "rabi"], default="kharif")
    seasons = serializers.IntegerField(min_value=8, max_value=8, default=8)
    season_water_tiers = serializers.ListField(child=serializers.ChoiceField(choices=["low", "medium", "high"]),
                                               min_length=8, max_length=8)
    cycle_water_cap_mm = serializers.FloatField(min_value=1, max_value=100000)
    soil = serializers.ChoiceField(choices=["unknown", "sandy", "loam", "clay", "silt"], default="unknown")
    analogs_through = serializers.DateField(required=False)

    def validate_current(self, values):
        if len(values) not in (0, 2, 8) or set(values) - set(crops()):
            raise serializers.ValidationError("Supply two alternating crops or eight catalog crops.")
        return values

    def validate_previous_crop(self, value):
        if value is not None and value not in crops():
            raise serializers.ValidationError("Unknown crop.")
        return value

    def validate_cycle_water_cap_mm(self, value):
        if not isfinite(value):
            raise serializers.ValidationError("Choose a finite water cap.")
        return value

    def validate_priorities(self, values):
        return sorted(set(values))


class ShiftInput(serializers.Serializer):
    temperature_delta_c = serializers.ChoiceField(choices=[0, 2], default=0)
    rainfall_delta_pct = serializers.ChoiceField(choices=[0, -30], default=0)


def archive_reason(run):
    field = run.field
    if run.inputs.get("location") != field_location(field):
        return "location_changed"
    current = DatasetLink.objects.filter(field=field, source="nasa_power", snapshot_id=run.historical_snapshot_id,
        snapshot__key=snapshot_key("nasa_power", field_location(field), local_end_year(field)),
        snapshot__expires_at__gt=timezone.now())
    link = current.values("snapshot__payload__location").first()
    if not link:
        return "history_replaced_or_expired"
    if not matches_point({"location": link["snapshot__payload__location"]}, field_location(field)):
        return "location_changed"
    return None


class RunResponse(serializers.ModelSerializer):
    worker_online = serializers.SerializerMethodField()

    def to_representation(self, instance):
        """Expose coverage for older runs from their recorded trace, without overwriting it."""
        data = super().to_representation(instance)
        results = data.get("results") or {}
        trace = results.get("trace", {}).get("knn")
        if trace is not None:
            source = dict(results.get("provenance", {}), analog_confidence=observation_quality(trace))
            data["results"] = dict(results, provenance=source)
        return data

    def get_worker_online(self, obj) -> bool:
        from climate.jobs import worker_online
        return worker_online()

    archive_reason = serializers.SerializerMethodField()

    def get_archive_reason(self, obj) -> str | None:
        return archive_reason(obj)
    status = serializers.CharField(source="state")
    field_id = serializers.UUIDField(read_only=True)
    poll_url = serializers.SerializerMethodField()

    class Meta:
        model = RotationRun
        fields = ["id", "field_id", "status", "poll_url", "engine_version", "inputs", "results", "archive_reason", "worker_online"]

    def get_poll_url(self, run) -> str:
        return f"/api/v1/rotation-runs/{run.pk}"


def owned_run(user, pk):
    return get_object_or_404(RotationRun, pk=pk, field__farm__owner=user)


def linked_snapshot(field, source):
    link = DatasetLink.objects.select_related("snapshot").filter(field=field, source=source).first()
    if link and link.snapshot.key == snapshot_key(source, field_location(field), local_end_year(field)):
        if source == "nasa_power" and not matches_point(link.snapshot.payload, field_location(field)):
            return None
        return link.snapshot
    return None


class RunList(APIView):
    """Start an asynchronous baseline rotation comparison for a saved field."""

    @extend_schema(request=RunInput, responses={202: RunResponse})
    def post(self, request, pk):
        field = get_object_or_404(Field.objects.select_related("farm"), pk=pk, farm__owner=request.user)
        body = RunInput(data=request.data)
        body.is_valid(raise_exception=True)
        inputs = dict(body.validated_data)
        yesterday = datetime.now(ZoneInfo(field.farm.timezone)).date() - timedelta(days=1)
        cutoff = inputs.pop("analogs_through", yesterday)
        if cutoff > yesterday:
            raise serializers.ValidationError({"analogs_through": "Choose a date through yesterday in the farm time zone."})
        snapshot = linked_snapshot(field, "nasa_power")
        if snapshot is None or snapshot.expires_at <= timezone.now():
            return Response({"code": "historical_climate_required", "message": "Fetch the 20-year NASA history first.",
                             "expert_guidance": GUIDANCE}, status=409)
        history = field.current_crops if len(field.current_crops) in (2, 8) else []
        inputs.setdefault("current", history)
        inputs.update(analogs_through=cutoff.isoformat(), water_access=field.water_access, location=field_location(field))
        run = enqueue(field, snapshot, inputs)
        return Response(RunResponse(run).data, status=202)


class RunDetail(APIView):
    @extend_schema(responses=RunResponse)
    def get(self, request, pk):
        return Response(RunResponse(owned_run(request.user, pk)).data)


class Comparison(APIView):
    @extend_schema(request=ComparisonInput, responses=dict)
    def post(self, request, pk):
        from records.models import Estimate
        from .algorithms.comparison import compare

        run = owned_run(request.user, pk)
        if run.baseline_id or run.state not in ('ready', 'partial') or archive_reason(run) or not run.results.get('variants'):
            return Response({'code': 'active_baseline_required'}, status=409)
        form = ComparisonInput(data=request.data)
        form.is_valid(raise_exception=True)
        args = form.validated_data
        estimate = None
        if args.get('estimate_id'):
            estimate = get_object_or_404(Estimate, pk=args['estimate_id'], run=run).payload
            assumptions = estimate.get('assumptions', {})
            if (estimate.get('version') != 'profit-1' or assumptions.get('run') != str(run.pk)
                    or not assumptions.get('area') or not estimate.get('results')):
                return Response({'code': 'incompatible_estimate'}, status=409)
        return Response(dict(compare(run.inputs, run.results, args.get('weights'), estimate),
                             expert_guidance=GUIDANCE))


class WhatIf(APIView):
    @extend_schema(request=ShiftInput, responses={202: RunResponse})
    def post(self, request, pk):
        original = owned_run(request.user, pk)
        if archive_reason(original):
            return Response({"code": "archived_baseline_refresh_required"}, status=409)
        if original.baseline_id or original.state not in ("ready", "partial"):
            return Response({"code": "completed_baseline_required"}, status=409)
        shift = ShiftInput(data=request.data)
        shift.is_valid(raise_exception=True)
        scenario = {**shift.validated_data, "baseline_run": str(original.pk)}
        run = enqueue(original.field, original.historical_snapshot, original.inputs, original, scenario)
        return Response(RunResponse(run).data, status=202)


class AlertTrees(APIView):
    @extend_schema(responses=dict)
    def get(self, request, version):
        if version != VERSION:
            return Response({"code": "unknown_tree_version"}, status=404)
        return Response({"version": VERSION, "trees": [structure(mode, hazard) for mode, hazard in rules()],
                         "expert_guidance": GUIDANCE})


def forecast_response(field):
    from coreui.models import AlertAcknowledgement

    snapshot = linked_snapshot(field, "open_meteo")
    base = {"source": "Open-Meteo", "period": "forecast", "tree_version": VERSION, "expert_guidance": GUIDANCE}
    if snapshot is None or snapshot.expires_at <= timezone.now():
        return {**base, "status": "unavailable", "items": [],
                "reason": "forecast_stale" if snapshot else "forecast_not_fetched"}
    try:
        tz = ZoneInfo(snapshot.payload.get("timezone", field.farm.timezone))
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        tz = ZoneInfo(field.farm.timezone)
    today = datetime.now(tz).date()
    alerts = forecast_alerts(snapshot.payload["days"], today)
    missing = [row for row in alerts if row["status"] == "unavailable"]
    items = []
    for row in alerts:
        if row["status"] == "ready":
            alert_id = uuid5(NAMESPACE_URL, f"agroshift:{field.pk}:{row['date']}:{row['hazard']}:{row['severity']}")
            items.append({**row, "id": alert_id})
    acknowledged = set(AlertAcknowledgement.objects.filter(field=field, pk__in=[row["id"] for row in items])
                       .values_list("pk", flat=True))
    for row in items:
        row["acknowledged"] = row["id"] in acknowledged
    return {**base, "status": "partial" if missing else "ready", "snapshot_id": snapshot.pk,
            "fetched_at": snapshot.fetched_at, "items": items, "missing": missing,
            "start": today, "end": today + timedelta(days=2)}


class FieldAlerts(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = get_object_or_404(Field.objects.select_related("farm"), pk=pk, farm__owner=request.user)
        return Response(forecast_response(field))
