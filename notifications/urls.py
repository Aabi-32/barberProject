from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import DeviceTokenView, NotificationsView

router = SimpleRouter()
router.register('notifications', NotificationsView, basename='notification')

urlpatterns = [
    path('', include(router.urls)),
    path('device/', DeviceTokenView.as_view(), name='device-token'),
]
