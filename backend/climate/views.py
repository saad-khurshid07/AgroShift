from datetime import timedelta
from hashlib import sha256
from math import isfinite

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from farms.models import Field

from .jobs import SOURCES, enqueue, field_location, local_end_year, reserve_provider, snapshot_key
from .jobs import matches_point, worker_online
from .models import DatasetLink, Job, PlaceCache
from .providers import ProviderError, request, response_json

GUIDANCE = "Check these results with a local agricultural expert."


class JobRequest(serializers.Serializer):
    sources = serializers.ListField(child=serializers.ChoiceField(choices=SOURCES), min_length=1, max_length=len(SOURCES))

    def validate_sources(self, sources):
        if len(set(sources)) != len(sources):
            raise serializers.ValidationError("Sources must be unique.")
        return sources


class JobResponse(serializers.ModelSerializer):
    status = serializers.CharField(source="state")

    class Meta:
        model = Job
        fields = ["id", "status", "results", "attempts", "created_at", "sources"]


class FieldDataJobs(APIView):
    @extend_schema(request=JobRequest, responses={202: JobResponse})
    def post(self, request, pk):
        field = get_object_or_404(Field, pk=pk, farm__owner=request.user)
        body = JobRequest(data=request.data)
        body.is_valid(raise_exception=True)
        job = enqueue(field, body.validated_data["sources"])
        return Response(JobResponse(job).data, status=202)


class JobDetail(APIView):
    @extend_schema(responses=JobResponse)
    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk, field__farm__owner=request.user)
        return Response({**JobResponse(job).data, "worker_online": worker_online()})


class FieldData(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = get_object_or_404(Field.objects.select_related("farm"), pk=pk, farm__owner=request.user)
        result = {source: {"status": "unavailable", "source": source} for source in SOURCES}
        pending = Job.objects.filter(field=field, location=field_location(field), state__in=["queued", "running"])
        result["active_jobs"] = JobResponse(pending.order_by("created_at"), many=True).data
        result["worker_online"] = worker_online()
        for link in DatasetLink.objects.filter(field=field).select_related("snapshot"):
            snapshot = link.snapshot
            if (snapshot.key != snapshot_key(link.source, field_location(field), local_end_year(field))
                    or link.source == "nasa_power" and not matches_point(snapshot.payload, field_location(field))):
                result[link.source]["reason"] = "location_window_or_version_changed"
                continue
            payload = {name: value for name, value in snapshot.payload.items() if name not in ("daily", "raw_windows", "location", "feature_table")}
            if link.source == "nasa_power":
                from rotation.algorithms.periods import for_archive
                table = for_archive(snapshot.payload, field_location(field))
                payload["periods"] = table.get("years", {})
                payload["monthly_profile"] = table.get("profile", {})
                if table.get("profile"):
                    from rotation.algorithms.scoring import Scorer
                    from rotation.algorithms.catalog import crops, stage_at
                    profile = {int(m): values for m, values in table["profile"].items()}
                    scorer = Scorer(profile, field.water_access, "unknown", None)
                    payload["crop_months"] = {
                        slug: {str((crops()[slug]["sow_month"] + offset - 1) % 12 + 1): {
                            "stage": stage_at(crops()[slug], offset)["key"],
                            "sensitive": sensitive, "stress": risk, "drought": dry,
                        } for offset, (dry, sensitive, risk) in enumerate(months)}
                        for slug, months in scorer.evidence.items()
                    }
            result[link.source] = {
                **payload, "status": "stale" if snapshot.expires_at <= timezone.now() else "ready",
                "fetched_at": snapshot.fetched_at, "snapshot_id": snapshot.pk,
            }
        return Response({**result, "expert_guidance": GUIDANCE})


class MapConfig(APIView):
    @extend_schema(responses=dict)
    def get(self, request):
        return Response({"esri_imagery": settings.ENABLE_ESRI_IMAGERY, "place_search": bool(settings.PLACE_CONTACT or settings.CONTACT_EMAIL)})


class PlaceQuery(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=120)
    lang = serializers.ChoiceField(choices=['en','ur'], default='en')
    scope = serializers.ChoiceField(choices=['pk','world'], default='pk')


class PlaceSearch(APIView):
    @extend_schema(parameters=[PlaceQuery], responses=dict)
    def get(self, request_obj):
        query = PlaceQuery(data=request_obj.query_params)
        query.is_valid(raise_exception=True)
        term = " ".join(query.validated_data["q"].split())
        lang = query.validated_data['lang']
        scope = query.validated_data['scope']
        key = sha256('\n'.join([settings.PLACE_URL, scope, lang, term.casefold()]).encode()).hexdigest()
        contact = settings.PLACE_CONTACT or settings.CONTACT_EMAIL
        cached = PlaceCache.objects.filter(query=key, expires_at__gt=timezone.now()).first()
        if cached:
            return Response({"results": cached.results, "source": "OpenStreetMap Nominatim"})
        if not contact:
            return Response({"code": "place_search_unconfigured"}, status=503)
        if not reserve_provider("nominatim", timedelta(seconds=1)):
            return Response({"code": "place_search_busy"}, status=429, headers={"Retry-After": "1"})
        try:
            data = response_json(request(
                settings.PLACE_URL,
                {"q": term, "format": "jsonv2", "limit": 5,
                 "accept-language": "ur,en" if lang == "ur" else "en,ur",
                 **({"countrycodes":"pk"} if scope == "pk" else {})},
                headers={"User-Agent": f"AgroShift/1.0 ({contact})"}, timeout=(4, 8),
            ))
            if not isinstance(data, list):
                raise ValueError
            results = []
            for item in data[:5]:
                lat, lon = float(item['lat']), float(item['lon'])
                if not (isfinite(lat) and isfinite(lon) and abs(lat)<=90 and abs(lon)<=180 and isinstance(item['display_name'],str)):
                    raise ValueError
                results.append(dict(label=item["display_name"],latitude=lat,longitude=lon))
        except (ProviderError, KeyError, TypeError, ValueError, OverflowError):
            return Response({"code": "place_search_unavailable"}, status=503)
        PlaceCache.objects.update_or_create(query=key, defaults={
            "results": results, "expires_at": timezone.now() + timedelta(days=7),
        })
        return Response({"results": results, "source": "OpenStreetMap Nominatim"})
