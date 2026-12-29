import uuid

from django.db import models

from farms.models import Field


class Snapshot(models.Model):
    key = models.CharField(max_length=64, db_index=True)
    provider = models.CharField(max_length=30)
    payload = models.JSONField()
    fetched_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)


class DatasetLink(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    source = models.CharField(max_length=30)
    snapshot = models.ForeignKey(Snapshot, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["field", "source"], name="field_dataset_source")]


class Job(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    request_key = models.CharField(max_length=64)
    sources = models.JSONField()
    location = models.JSONField()
    window_end_year = models.PositiveSmallIntegerField()
    state = models.CharField(max_length=12, default="queued", db_index=True)
    results = models.JSONField(default=dict)
    attempts = models.PositiveIntegerField(default=0)
    lease_token = models.UUIDField(null=True)
    lease_until = models.DateTimeField(null=True)
    next_run = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["field", "request_key"], condition=models.Q(state__in=["queued", "running"]),
                name="unique_active_data_request",
            ),
        ]


class ProviderGate(models.Model):
    name = models.CharField(max_length=40, primary_key=True)
    next_request_at = models.DateTimeField(null=True)


class PlaceCache(models.Model):
    query = models.CharField(max_length=120, primary_key=True)
    results = models.JSONField()
    expires_at = models.DateTimeField()
