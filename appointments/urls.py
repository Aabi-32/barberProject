from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import appointmentsView, TimeslotsView, WorkingHoursView


router = SimpleRouter()
router.register('appointments', appointmentsView, basename='appointment')
router.register('timeslots', TimeslotsView, basename='timeslot')
router.register('working-hours', WorkingHoursView, basename='working-hours')

urlpatterns = [
    path('', include(router.urls)),
]
