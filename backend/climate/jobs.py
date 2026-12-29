"""Claim and execute provider jobs without blocking HTTP requests."""
import hashlib
import json
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from farms.models import Field

from .models import DatasetLink, Job, ProviderGate, Snapshot
from .providers import ProviderError, nasa_history, open_meteo_forecast, soil_profile

SOURCES = ("nasa_power", "soilgrids", "open_meteo")
MAX_ATTEMPTS = 3
LEASE_DURATION = timedelta(minutes=12)
TTL = {"nasa_power": timedelta(days=30), "soilgrids": timedelta(days=30), "open_meteo": timedelta(minutes=10)}


def key_for(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def field_location(field):
    return [str(field.latitude), str(field.longitude)]


def matches_point(payload, location):
    """Reject conflicting coordinates. Older snapshots still require a matching cache key."""
    point = payload.get("location")
    if point is None:
        return True
    try:
        return isinstance(point, (list, tuple)) and tuple(map(float, point)) == tuple(map(float, location))
    except (ValueError, TypeError):
        return False


def local_end_year(field):
    return datetime.now(ZoneInfo(field.farm.timezone)).year - 1


def snapshot_key(source, location, end_year):
    return key_for("power-v2" if source == "nasa_power" else "v1", source, location, end_year if source == "nasa_power" else None)


def enqueue(field, sources):
    with transaction.atomic():
        field = Field.objects.select_for_update().select_related("farm").get(pk=field.pk)
        location, end_year = field_location(field), local_end_year(field)
        order = sorted(sources)
        key = key_for(location, end_year, order)
        job, _ = Job.objects.get_or_create(
            field=field, request_key=key, state__in=["queued", "running"],
            defaults={"sources": order, "location": location, "window_end_year": end_year,
                      "next_run": timezone.now()},
        )
        return job


def claim():
    now = timezone.now()
    with transaction.atomic():
        jobs = Job.objects.select_for_update(skip_locked=True)
        expired = Q(state="running", lease_until__lte=now)
        for abandoned in jobs.filter(expired, attempts__gte=MAX_ATTEMPTS)[:10]:
            abandoned.state = "failed"
            abandoned.results = {
                source: abandoned.results.get(source, {"status": "unavailable", "code": "worker_lease_expired"})
                for source in abandoned.sources
            }
            abandoned.save(update_fields=["state", "results"])
        job = jobs.filter(Q(state="queued", next_run__lte=now) | expired, attempts__lt=MAX_ATTEMPTS).order_by(
            "next_run", "created_at",
        ).first()
        if job is not None:
            job.state = "running"
            job.lease_token = uuid.uuid4()
            job.lease_until = now + LEASE_DURATION
            job.attempts += 1
            job.save(update_fields=["state", "lease_token", "lease_until", "attempts"])
        return job


def reserve_provider(name, minimum_interval):
    with transaction.atomic():
        gate, _ = ProviderGate.objects.select_for_update().get_or_create(name=name)
        now = timezone.now()
        if gate.next_request_at and gate.next_request_at > now:
            return False
        gate.next_request_at = now + minimum_interval
        gate.save(update_fields=["next_request_at"])
        return True


WORKER = "data-worker-heartbeat"


def heartbeat():
    """Use the existing shared clock table, with a distinct non-provider key."""
    now = timezone.now()
    if not ProviderGate.objects.filter(pk=WORKER, next_request_at__gt=now + timedelta(seconds=30)).exists():
        ProviderGate.objects.update_or_create(pk=WORKER, defaults={"next_request_at": now + timedelta(seconds=45)})


def worker_online():
    return ProviderGate.objects.filter(pk=WORKER, next_request_at__gt=timezone.now()).exists()


def evidence(payload, location):
    if payload.get("daily") and not payload.get("feature_table"):
        from rotation.algorithms.periods import build
        payload["feature_table"] = build(payload["daily"], float(location[0]))
    return payload


def fetch_snapshot(source, location, end_year):
    key = snapshot_key(source, location, end_year)
    lock = int(key[:16], 16) - (1 << 63)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [lock])
        if not cursor.fetchone()[0]:
            raise ProviderError("dataset_fetch_in_progress", True)
    try:
        cached = Snapshot.objects.filter(key=key, expires_at__gt=timezone.now()).order_by("-fetched_at").first()
        if cached and (source != "nasa_power" or matches_point(cached.payload, location)):
            if source == "nasa_power" and cached.payload.get("daily") and "feature_table" not in cached.payload:
                payload = evidence(cached.payload, location)
                return Snapshot.objects.create(key=key, provider=source, payload=payload, expires_at=cached.expires_at)
            return cached
        if source == "nasa_power":
            payload = evidence(nasa_history(location, end_year), location)
        elif source == "open_meteo":
            payload = open_meteo_forecast(location)
        else:
            if not reserve_provider("soilgrids_rest", timedelta(seconds=13)):
                raise ProviderError("soilgrids_rate_wait", True)
            payload = soil_profile(location)
        return Snapshot.objects.create(
            key=key, provider=source, payload=payload, expires_at=timezone.now() + TTL[source],
        )
    finally:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_unlock(%s)", [lock])


def process(job):
    field = Field.objects.select_related("farm").filter(pk=job.field_id).first()
    if not field or field_location(field) != job.location or (
            "nasa_power" in job.sources and local_end_year(field) != job.window_end_year):
        Job.objects.filter(pk=job.pk, lease_token=job.lease_token).update(
            state="failed", lease_until=None, lease_token=None,
            results={s: {"status": "unavailable", "code": "field_or_window_changed"} for s in job.sources})
        return
    results = dict(job.results)
    retries = False
    for source in job.sources:
        heartbeat()
        if results.get(source, {}).get("status") == "ready" and DatasetLink.objects.filter(
                field=field, source=source, snapshot__key=snapshot_key(source, job.location, job.window_end_year),
                snapshot__expires_at__gt=timezone.now()).exists():
            continue
        try:
            snapshot = fetch_snapshot(source, job.location, job.window_end_year)
        except ProviderError as exc:
            retries |= exc.retryable and job.attempts < MAX_ATTEMPTS
            results[source] = {"status": "unavailable", "code": exc.code}
            continue
        with transaction.atomic():
            active = Job.objects.select_for_update().filter(pk=job.pk, lease_token=job.lease_token,
                                                           lease_until__gt=timezone.now()).first()
            if active is None:
                return
            field = Field.objects.select_for_update().select_related("farm").get(pk=job.field_id)
            if (field_location(field) != job.location
                    or (source == "nasa_power" and local_end_year(field) != job.window_end_year)):
                results[source] = {"status": "unavailable", "code": "field_or_window_changed"}
            else:
                DatasetLink.objects.update_or_create(field=field, source=source, defaults={"snapshot": snapshot})
                results[source] = {"status": "ready", "snapshot_id": snapshot.pk}
            active.results = results
            active.save(update_fields=["results"])
    if retries:
        state = "queued"
    elif all(row["status"] == "ready" for row in results.values()):
        state = "ready"
    else:
        state = "partial" if any(row["status"] == "ready" for row in results.values()) else "failed"
    Job.objects.filter(pk=job.pk, lease_token=job.lease_token, lease_until__gt=timezone.now()).update(
        results=results, state=state, lease_token=None, lease_until=None,
        next_run=timezone.now() + timedelta(seconds=20 * (2 ** (job.attempts - 1))),
    )
