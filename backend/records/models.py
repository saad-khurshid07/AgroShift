import uuid

from django.db import models

from farms.models import Field


class FarmRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    type = models.CharField(max_length=8, choices=[(k, k) for k in ("task", "note", "cost", "sale", "price")])
    date = models.DateField()
    description = models.CharField(max_length=300)
    amount = models.DecimalField(max_digits=13, decimal_places=2, null=True, blank=True)
    unit = models.CharField(max_length=30, blank=True)
    done = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created"]
        indexes = [models.Index(fields=["field", "date"])]


class Estimate(models.Model):
    """Owner-only snapshot. Never included in FarmRecord totals."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey('rotation.RotationRun', on_delete=models.CASCADE)
    payload = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)
