from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet, mixins

from .models import Appointments, Timeslots, WorkingHours
from .serializers import appointmentSerializer, timeslottSerializer, WorkingHourSerializer
from .services import appointmentService, timeslotService, workingHoursService, AppointmentException


class IsBarber(BasePermission):
   
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'barber'




class appointmentsView(GenericViewSet):

    serializer_class = appointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return appointmentService.get_user_appointments(self.request.user)

    def list(self, request):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    def create(self, request):
        timeslot_id = request.data.get('timeslot')
        barber_id = request.data.get('barber')

        try:
            appointment = appointmentService.book_appointment(
                timeslot_id=timeslot_id,
                customer=request.user,
                barber_id=barber_id,
            )
        except AppointmentException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(appointment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        try:
            appointment = self.get_queryset().get(pk=pk)
        except Appointments.DoesNotExist:
            return Response({"error": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(appointment)
        return Response(serializer.data)

    @action(detail=True, methods=['PATCH'])
    def confirm(self, request, pk=None):
        try:
            appointment = self.get_queryset().get(pk=pk)
        except Appointments.DoesNotExist:
            return Response({"error": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)

        if appointment.barber_id != request.user.id:
            return Response(
                {"error": "Only the assigned barber can confirm this appointment."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            appointmentService.confirm_appointment(appointment)
        except AppointmentException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Appointment confirmed."})

    @action(detail=True, methods=['POST'])
    def cancel(self, request, pk=None):
        try:
            appointment = self.get_queryset().get(pk=pk)
        except Appointments.DoesNotExist:
            return Response({"error": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            appointmentService.cancel_appointment(appointment)
        except AppointmentException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Appointment is canceled."})

    @action(detail=False, methods=['GET'])
    def booking_history(self, request):
        queryset = appointmentService.appointment_history(request.user)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['GET'])
    def status(self, request, pk=None):
        try:
            appointment = self.get_queryset().get(pk=pk)
        except Appointments.DoesNotExist:
            return Response({"error": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)

        return Response({"status": appointmentService.appointment_status(appointment)})

    @action(detail=True, methods=['PATCH'])
    def complete(self, request, pk=None):
        try:
            appointment = self.get_queryset().get(pk=pk)
        except Appointments.DoesNotExist:
            return Response({"error": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            appointmentService.complete_appointment(appointment)
        except AppointmentException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Appointment marked as complete."})




class TimeslotsView(mixins.ListModelMixin, GenericViewSet):

    serializer_class = timeslottSerializer

    def get_permissions(self):
        # Only barbers can view their own schedule or block slots.
        if self.action in ('my_schedule', 'block'):
            return [IsBarber()]
        return [IsAuthenticated()]

    def get_queryset(self):
        barber_id = self.request.query_params.get('barber_id')
        date = self.request.query_params.get('date')
        return timeslotService.get_available_timeslots(barber_id, date)

    def list(self, request):
        barber_id = request.query_params.get('barber_id')
        date = request.query_params.get('date')
        if not barber_id or not date:
            return Response(
                {"error": "Both 'barber_id' and 'date' query parameters are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['GET'])
    def my_schedule(self, request):
       
        schedule = timeslotService.get_barber_schedule(request.user)
        serializer = self.get_serializer(schedule, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['PATCH'])
    def block(self, request, pk=None):
        """Lets a barber block one of their own timeslots."""
        try:
            blocked_slot = timeslotService.block_timeslot(
                timeslot_id=pk,
                barber=request.user,
            )
        except AppointmentException as e:
            return Response({"error": e.message}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(blocked_slot)
        return Response(
            {"message": "Timeslot has been blocked.", "slot": serializer.data},
            status=status.HTTP_200_OK,
        )




class WorkingHoursView(ModelViewSet):
    
    serializer_class = WorkingHourSerializer
    permission_classes = [IsBarber]
   
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        return WorkingHours.objects.filter(barber=self.request.user).order_by('day_of_week')

    def perform_create(self, serializer):
        working_hour = serializer.save(barber=self.request.user)
        workingHoursService.sync_timeslots(barber=self.request.user, working_hour=working_hour)

    def perform_update(self, serializer):
        working_hour = serializer.save()
        workingHoursService.sync_timeslots(barber=self.request.user, working_hour=working_hour)
