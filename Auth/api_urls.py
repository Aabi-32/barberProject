from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import AdminUsersView, BarbersView

router = SimpleRouter()
router.register('barbers', BarbersView, basename='barber')
router.register('admin/users', AdminUsersView, basename='admin-user')

urlpatterns = [
    path('', include(router.urls)),
]
