from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from .serializers import DeviceTokenSerializer, NotificationSerializer
from .services import notificationService


class NotificationsView(mixins.ListModelMixin, mixins.RetrieveModelMixin, GenericViewSet):

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]  # noqa: RUF012

    def get_queryset(self):
        return notificationService.get_user_notifications(self.request.user)

    @action(detail=True, methods=['PATCH'])
    def read(self, request, pk=None):
        updated = notificationService.mark_as_read(notification_id=pk, user=request.user)
        if not updated:
            return Response({"error": "Notification not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"message": "Notification marked as read."})

    @action(detail=False, methods=['POST'])
    def mark_all_read(self, request):
        notificationService.mark_all_read(request.user)
        return Response({"message": "All notifications marked as read."})


class DeviceTokenView(APIView):
    """Register or remove the FCM device token for the authenticated user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=DeviceTokenSerializer,
        responses={201: OpenApiResponse(description="Device registered.")},
        description="Registers (or replaces) the FCM device token for the authenticated user.",
    )
    def post(self, request):
        serializer = DeviceTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device = notificationService.register_device(
            user=request.user,
            token=serializer.validated_data['token'],
            device_type=serializer.validated_data['device_type'],
        )
        return Response(
            {"message": "Device registered.", "device_type": device.device_type},
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        responses={204: OpenApiResponse(description="Device unregistered.")},
        description="Removes the FCM device token for the authenticated user.",
    )
    def delete(self, request):
        notificationService.unregister_device(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
