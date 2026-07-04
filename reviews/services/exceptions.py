class ReviewException(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


class AppointmentNotFoundException(ReviewException):
    def __init__(self):
        super().__init__("Appointment not found.")


class NotYourAppointmentException(ReviewException):
    def __init__(self):
        super().__init__("You can only review your own appointments.")


class AppointmentNotCompletedException(ReviewException):
    def __init__(self):
        super().__init__("You can only review completed appointments.")


class ReviewAlreadyExistsException(ReviewException):
    def __init__(self):
        super().__init__("You have already submitted a review for this appointment.")
