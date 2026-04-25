from rest_framework import serializers


class PlatformConfigSerializer(serializers.Serializer):
    max_devices = serializers.IntegerField(min_value=1, default=5)
    allow_inactive_login = serializers.BooleanField(default=True)


class PlatformSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=100)
    config = PlatformConfigSerializer()
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class PlatformUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    config = PlatformConfigSerializer(required=False)
