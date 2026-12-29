"""Comparison requests must provide a complete vector or use the run defaults."""
from rest_framework import serializers
from .algorithms.comparison import KEYS


class ComparisonInput(serializers.Serializer):
    weights = serializers.DictField(child=serializers.FloatField(min_value=0, max_value=5), required=False)
    estimate_id = serializers.UUIDField(required=False)

    def validate_weights(self, values):
        if set(values) != set(KEYS) or any(not 0 <= v <= 5 for v in values.values()):
            raise serializers.ValidationError("Supply all six finite weights from 0 to 5.")
        return {k: values[k] for k in KEYS}
