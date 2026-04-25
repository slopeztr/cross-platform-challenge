from rest_framework import serializers


class DeviceSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=100)
    ip_address = serializers.IPAddressField()
    is_active = serializers.BooleanField(read_only=True)
    last_seen = serializers.DateTimeField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class DeviceCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    ip_address = serializers.IPAddressField()


class DeviceUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    ip_address = serializers.IPAddressField(required=False)
    is_active = serializers.BooleanField(required=False)
