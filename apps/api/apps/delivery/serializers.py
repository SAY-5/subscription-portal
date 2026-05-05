"""Delivery preference serializers."""
from __future__ import annotations

from rest_framework import serializers

from .models import DeliveryFrequency, DeliveryPreference


class AddressSerializer(serializers.Serializer):
    line1 = serializers.CharField(max_length=200)
    line2 = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100)
    region = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=20)
    country = serializers.CharField(max_length=2, min_length=2)


class DeliveryPreferenceSerializer(serializers.ModelSerializer):
    address = AddressSerializer(required=False)

    class Meta:
        model = DeliveryPreference
        fields = ("frequency", "preferred_dow", "address", "updated_at")
        read_only_fields = ("updated_at",)

    def to_internal_value(self, data: dict) -> dict:
        # Address must be validated as a complete object even on PATCH —
        # partial updates of an embedded address are not supported by the API.
        if "address" in data and not isinstance(data["address"], dict):
            raise serializers.ValidationError({"address": "Must be an object"})
        if "address" in data:
            address_ser = AddressSerializer(data=data["address"])
            address_ser.is_valid(raise_exception=True)
        return super().to_internal_value(data)

    def validate_preferred_dow(self, value: int) -> int:
        if not 0 <= value <= 6:
            raise serializers.ValidationError("preferred_dow must be 0..6 (Mon..Sun)")
        return value

    def validate_frequency(self, value: str) -> str:
        if value not in DeliveryFrequency.values:
            raise serializers.ValidationError(f"frequency must be one of {DeliveryFrequency.values}")
        return value

    def update(self, instance: DeliveryPreference, validated_data: dict) -> DeliveryPreference:
        address = validated_data.pop("address", None)
        if address is not None:
            instance.address = dict(address)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        return instance
