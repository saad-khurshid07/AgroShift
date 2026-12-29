import uuid

from django.db import models

from climate.models import Snapshot
from farms.models import Field


class RotationRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    historical_snapshot = models.ForeignKey(Snapshot, on_delete=models.PROTECT, related_name="rotation_baselines")
    recent_snapshot = models.ForeignKey(Snapshot, on_delete=models.PROTECT, null=True, related_name="rotation_season_observations")
    baseline = models.ForeignKey("self", on_delete=models.CASCADE, null=True, related_name="scenarios")
    engine_version = models.CharField(max_length=30)
    request_key = models.CharField(max_length=64)
    inputs = models.JSONField()
    scenario = models.JSONField(default=dict)
    state = models.CharField(max_length=12, default="queued", db_index=True)
    results = models.JSONField(default=dict)
    attempts = models.PositiveSmallIntegerField(default=0)
    lease_token = models.UUIDField(null=True)
    lease_until = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["field", "request_key"], name="unique_versioned_rotation_request")]


class ReportShare(models.Model):
    """Only the digest of the bearer capability is retained."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(RotationRun, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField(db_index=True)
    payload = models.JSONField()
