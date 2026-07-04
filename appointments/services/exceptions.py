class AppointmentException(Exception):
    """Base class for all appointment domain errors. Catch this in views
    to turn known business-rule violations into 400 responses, and let
    anything else propagate as a real 500."""

    default_code = "appointment_error"
    default_message = "An error occurred while processing the appointment."

    def __init__(self, message=None, code=None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        super().__init__(self.message)


class TimeslotNotFoundException(AppointmentException):
    default_code = "timeslot_not_found"

    def __init__(self):
        super().__init__("The requested timeslot does not exist.")


class TimeslotAlreadyBookedException(AppointmentException):
    default_code = "timeslot_already_booked"

    def __init__(self, start_datetime):
        super().__init__(f"The timeslot at {start_datetime} is already booked.")


class BarberNotAvailableException(AppointmentException):
    default_code = "barber_not_available"

    def __init__(self, barber_status):
        super().__init__(f"The barber is currently '{barber_status}' and cannot accept new appointments.")


class BarberTimeslotMismatchException(AppointmentException):
    default_code = "barber_timeslot_mismatch"

    def __init__(self):
        super().__init__("This timeslot does not belong to the requested barber.")


class InvalidAppointmentTransitionException(AppointmentException):
    default_code = "invalid_appointment_transition"

    def __init__(self, current_status, action):
        super().__init__(f"Cannot {action} an appointment that is already '{current_status}'.")

class TimeslotHasActiveAppointmentException(AppointmentException):
    default_code = "timeslot_has_active_appointment"

    def __init__(self, current_status):
        super().__init__(f"Cannot block a timeslot that already has a '{current_status}' appointment.")
