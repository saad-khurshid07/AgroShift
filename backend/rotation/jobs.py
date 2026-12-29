"""Lease rotation runs and pin the climate inputs used by each result."""

import uuid
from datetime import date, timedelta
from importlib.metadata import version

import pandas as pd
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from threadpoolctl import threadpool_limits

from climate.jobs import key_for, matches_point
from climate.models import Snapshot
from climate.providers import ProviderError, nasa_period
from farms.models import Field

from .algorithms.features import frame, season_window
from .algorithms.knn import observation_quality
from .algorithms.periods import for_archive
from .engine import ENGINE_VERSION, baseline, what_if
from .models import RotationRun

MAX_ATTEMPTS = 3
SOFTWARE = {name: version(name) for name in ("numpy", "pandas", "scikit-learn")}


def enqueue(field, snapshot, inputs, prior=None, shift=None):
    """Deduplicate exact inputs and preserve source snapshots for reproducibility."""
    # A lagged current-season query should become eligible for another pull once its cache expires.
    recent_epoch = timezone.now().date().isoformat() if not prior and inputs["analogs_through"] > snapshot.payload.get("date_end", "9999-12-31") else None
    key = key_for(ENGINE_VERSION, SOFTWARE, snapshot.pk, recent_epoch, inputs, str(prior.pk) if prior else None, shift)
    with transaction.atomic():
        field = Field.objects.select_for_update().get(pk=field.pk)
        run, _ = RotationRun.objects.get_or_create(
            field=field, request_key=key,
            defaults={"historical_snapshot": snapshot, "inputs": inputs, "baseline": prior, "scenario": shift or {},
                      "engine_version": ENGINE_VERSION},
        )
        if run.state == "failed":
            run.state, run.attempts, run.results = "queued", 0, {}
            run.save(update_fields=["state", "attempts", "results"])
        return run


def claim():
    """Claim a queued run or recover an expired lease without double execution."""
    now = timezone.now()
    expired = Q(state="running", lease_until__lte=now)
    with transaction.atomic():
        runs = RotationRun.objects.select_for_update(skip_locked=True, of=("self",))
        for abandoned in runs.filter(expired, attempts__gte=MAX_ATTEMPTS)[:10]:
            abandoned.state = "failed"
            abandoned.results = {"status": "failed", "code": "worker_lease_expired"}
            abandoned.save(update_fields=["state", "results"])
        run = runs.filter(Q(state="queued") | expired, attempts__lt=MAX_ATTEMPTS).order_by("created_at").first()
        if run:
            run.state = "running"
            run.attempts += 1
            run.lease_token = uuid.uuid4()
            run.lease_until = now + timedelta(minutes=8)
            run.save(update_fields=["state", "attempts", "lease_token", "lease_until"])
        return run


def current_frame(run, history, latitude):
    """Supply observations from the same archive or one separately labeled recent NASA query."""
    cutoff = date.fromisoformat(run.inputs["analogs_through"])
    start, _ = season_window(cutoff)
    if history.empty:
        return None, None, "historical_observations_unavailable"
    archive_stop = history.index[-1].date()
    combined = history.loc[str(start):str(min(cutoff, archive_stop))]
    if cutoff <= archive_stop:
        return combined, None, None
    remote_start = max(start, archive_stop + timedelta(days=1))
    lat, lon = run.inputs["location"]
    key = key_for("nasa-season-v1", [lat, lon], remote_start.isoformat(), cutoff.isoformat())
    snapshot = Snapshot.objects.filter(key=key, expires_at__gt=timezone.now()).order_by("-fetched_at").first()
    try:
        if snapshot is None or not matches_point(snapshot.payload, [lat, lon]):
            payload = nasa_period([lat, lon], remote_start, cutoff)
            snapshot = Snapshot.objects.create(key=key, provider="nasa_recent", payload=payload,
                                               expires_at=timezone.now() + timedelta(days=1))
    except ProviderError as exc:
        return (combined if not combined.empty else None), None, exc.code
    remote = frame(snapshot.payload["daily"], latitude)
    return pd.concat([combined, remote]).sort_index(), snapshot, None


def process(run):
    """Compute the run and publish only while this worker owns its lease."""
    from .views import archive_reason
    if archive_reason(run):
        RotationRun.objects.filter(pk=run.pk, lease_token=run.lease_token).update(
            state="failed", results={"code": "field_or_window_changed"}, lease_token=None, lease_until=None)
        return
    latitude = float(run.inputs["location"][0])
    snapshot = run.historical_snapshot
    history = frame(snapshot.payload.get("daily", []), latitude)
    recent_snapshot = None
    with threadpool_limits(limits=1):
        if run.baseline_id:
            result = what_if(history, latitude, run.inputs, run.baseline.results, run.scenario)
            recent_snapshot = run.baseline.recent_snapshot
        else:
            recent, recent_snapshot, current_error = current_frame(run, history, latitude)
            result = baseline(history, recent, run.inputs, for_archive(snapshot.payload, run.inputs["location"]))
            if current_error:
                result["trace"]["knn"]["observation_warning"] = current_error
    knn_trace = (run.baseline.results if run.baseline_id else result).get("trace", {}).get("knn", {})
    result["provenance"] = {
        "analog_confidence": observation_quality(knn_trace),
        "historical_snapshot": snapshot.pk, "recent_snapshot": recent_snapshot.pk if recent_snapshot else None,
        "source": snapshot.payload.get("source", "NASA POWER"), "date_start": snapshot.payload.get("date_start"),
        "date_end": snapshot.payload.get("date_end"), "coverage": snapshot.payload.get("coverage", {}),
        "missing_by_year": snapshot.payload.get("missing_by_year", {}),
        "diagnostics": snapshot.payload.get("diagnostics", []),
        "confidence": snapshot.payload.get("confidence", "unknown"), "software_versions": SOFTWARE,
        "fetched_at": snapshot.fetched_at.isoformat(), "soil_basis": run.inputs["soil"],
    }
    RotationRun.objects.filter(pk=run.pk, lease_token=run.lease_token, lease_until__gt=timezone.now()).update(
        results=result, state=result["status"], recent_snapshot=recent_snapshot, lease_token=None, lease_until=None,
    )
