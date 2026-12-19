from rest_framework import serializers

from .models import Alert, Device, Measurement, Network


class MeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Measurement
        fields = ["id", "collected_at", "available", "latency_ms", "source", "is_simulated", "failure_reason"]


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = [
            "id",
            "priority",
            "status",
            "message",
            "explanation",
            "recommendation",
            "is_simulated",
            "created_at",
        ]


class DeviceSerializer(serializers.ModelSerializer):
    measurements = MeasurementSerializer(many=True, read_only=True)
    alerts = AlertSerializer(many=True, read_only=True)

    class Meta:
        model = Device
        fields = ["id", "name", "address", "device_type", "manufacturer", "location", "measurements", "alerts"]


class NetworkSerializer(serializers.ModelSerializer):
    devices = DeviceSerializer(many=True, read_only=True)

    class Meta:
        model = Network
        fields = ["id", "name", "description", "site", "devices"]
