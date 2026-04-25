from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.devices import services
from apps.devices.serializers import (
    DeviceCreateSerializer,
    DeviceSerializer,
    DeviceUpdateSerializer,
)


class DeviceListCreateView(APIView):

    @extend_schema(responses={200: DeviceSerializer(many=True)})
    def get(self, request):
        devices = services.list_for_user(request.user)
        return Response(DeviceSerializer(devices, many=True).data)

    @extend_schema(request=DeviceCreateSerializer, responses={201: DeviceSerializer})
    def post(self, request):
        serializer = DeviceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            device = services.register(request.user, **serializer.validated_data)
            return Response(DeviceSerializer(device).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_400_BAD_REQUEST)


class DeviceDetailView(APIView):

    @extend_schema(request=DeviceUpdateSerializer, responses={200: DeviceSerializer})
    def patch(self, request, device_id):
        serializer = DeviceUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            device = services.update(request.user, device_id, **serializer.validated_data)
            return Response(DeviceSerializer(device).data)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(responses={204: None})
    def delete(self, request, device_id):
        try:
            services.delete(request.user, device_id)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_404_NOT_FOUND)
