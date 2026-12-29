from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers

from .models import Crop, Farm, Field


class FarmSerializer(serializers.ModelSerializer):
    class Meta:
        model = Farm
        fields = ["id", "name", "timezone"]

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise serializers.ValidationError("Choose a valid IANA time zone.") from exc
        return value


class FieldSerializer(serializers.ModelSerializer):
    latitude = serializers.DecimalField(max_digits=8, decimal_places=5, min_value=Decimal("-90"), max_value=Decimal("90"))
    longitude = serializers.DecimalField(max_digits=8, decimal_places=5, min_value=Decimal("-180"), max_value=Decimal("180"))
    area_acres = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal(".01"),
                                           allow_null=True, required=False)
    current_crops = serializers.ListField(child=serializers.SlugField(max_length=50), max_length=8, required=False)

    class Meta:
        model = Field
        fields = ["id", "farm", "name", "latitude", "longitude", "area_acres", "water_access", "current_crops"]
        read_only_fields = ["id", "farm"]

    def validate_current_crops(self, slugs):
        valid = set(Crop.objects.filter(slug__in=slugs).values_list("slug", flat=True))
        if set(slugs) - valid:
            raise serializers.ValidationError("Unknown crop.")
        return slugs


class OwnedFarm:
    serializer_class = FarmSerializer

    def get_queryset(self):
        return Farm.objects.filter(owner=self.request.user).order_by("name", "id")


class FarmList(OwnedFarm, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class FarmDetail(OwnedFarm, generics.RetrieveUpdateDestroyAPIView):
    pass


class FieldList(generics.ListCreateAPIView):
    serializer_class = FieldSerializer

    def farm(self):
        return get_object_or_404(Farm, pk=self.kwargs["farm_id"], owner=self.request.user)

    def get_queryset(self):
        return self.farm().fields.order_by("name", "id")

    def perform_create(self, serializer):
        serializer.save(farm=self.farm())


class FieldDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = FieldSerializer

    def get_queryset(self):
        return Field.objects.filter(farm__owner=self.request.user)
