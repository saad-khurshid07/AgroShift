import uuid

from django.conf import settings
from django.db import models

from farms.models import Field
from rotation.models import RotationRun


class SavedPlan(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    run = models.ForeignKey(RotationRun, on_delete=models.CASCADE)
    kind = models.CharField(max_length=16)
    favorite = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["field", "run", "kind"], name="unique_saved_plan_variant"),
        ]


class AlertAcknowledgement(models.Model):
    id = models.UUIDField(primary_key=True)
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class WaterSettings(models.Model):
    field = models.OneToOneField(Field, on_delete=models.CASCADE)
    soil = models.CharField(max_length=8, default="unknown")
    weekday = models.PositiveSmallIntegerField(null=True, blank=True)
    start = models.TimeField(null=True, blank=True)
    duration_min = models.PositiveSmallIntegerField(default=60)
    reminder_min = models.PositiveSmallIntegerField(default=15)


class WaterEvent(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE)
    watered_on = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["field", "watered_on"], name="unique_field_watering_date")]


class PushSubscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    endpoint = models.URLField(max_length=2048, unique=True)
    keys = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


class ReminderDelivery(models.Model):
    subscription = models.ForeignKey(PushSubscription, on_delete=models.CASCADE)
    water = models.ForeignKey(WaterSettings, on_delete=models.CASCADE)
    turn_start = models.DateTimeField()
    state = models.CharField(max_length=12, default="pending")
    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["subscription", "water", "turn_start"], name="unique_canal_delivery"),
        ]
