from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminUser
from apps.platforms import services
from apps.platforms.serializers import PlatformSerializer, PlatformUpdateSerializer


class PlatformListCreateView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: PlatformSerializer(many=True)})
    def get(self, request):
        platforms = services.list_all()
        return Response(PlatformSerializer(platforms, many=True).data)

    @extend_schema(request=PlatformSerializer, responses={201: PlatformSerializer})
    def post(self, request):
        serializer = PlatformSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            platform = services.create(**serializer.validated_data)
            return Response(PlatformSerializer(platform).data, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_400_BAD_REQUEST)


class PlatformDetailView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: PlatformSerializer})
    def get(self, request, platform_id):
        try:
            platform = services.get(platform_id)
            return Response(PlatformSerializer(platform).data)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(request=PlatformUpdateSerializer, responses={200: PlatformSerializer})
    def patch(self, request, platform_id):
        serializer = PlatformUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            platform = services.update(platform_id, **serializer.validated_data)
            return Response(PlatformSerializer(platform).data)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(responses={200: PlatformSerializer})
    def delete(self, request, platform_id):
        try:
            platform = services.deactivate(platform_id)
            return Response(PlatformSerializer(platform).data)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_404_NOT_FOUND)
