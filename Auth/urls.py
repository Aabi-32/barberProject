from django.urls import path

from . import views, webhooks

urlpatterns = [
    path('me/', views.MeView.as_view(), name='me'),
    path('webhooks/clerk/', webhooks.clerk_webhook, name='clerk-webhook'),
]
