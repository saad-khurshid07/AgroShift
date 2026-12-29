import uuid

from django.conf import settings
from django.db import models


class Farm(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    timezone = models.CharField(max_length=64, default="Asia/Karachi")


class Field(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="fields")
    name = models.CharField(max_length=120)
    latitude = models.DecimalField(max_digits=8, decimal_places=5)
    longitude = models.DecimalField(max_digits=8, decimal_places=5)
    area_acres = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    water_access = models.CharField(max_length=16, choices=[
        ("canal", "Canal"), ("tubewell", "Tube well"), ("both", "Both"), ("rainfed", "Rainfed"),
    ], default="rainfed")
    current_crops = models.JSONField(default=list, blank=True)


class Crop(models.Model):
    slug = models.SlugField(primary_key=True)
    catalog = models.JSONField()


class PlanTemplate(models.Model):
    key = models.CharField(primary_key=True, max_length=100)
    cycle_years = models.PositiveSmallIntegerField()
    steps = models.JSONField()
