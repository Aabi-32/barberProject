from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import ReviewsView

router = SimpleRouter()
router.register('reviews', ReviewsView, basename='review')

urlpatterns = [path('', include(router.urls))]
