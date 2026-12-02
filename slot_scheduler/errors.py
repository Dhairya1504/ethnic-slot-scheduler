"""Domain errors. Every message is written to be shown directly to a customer."""


class SchedulerError(Exception):
    """Base class for all scheduler errors."""


class InvalidInputError(SchedulerError):
    """Bad name, phone, or a naive (timezone-less) datetime."""


class PastSlotError(SchedulerError):
    """Slot is in the past or inside the minimum lead time."""


class HolidayError(SchedulerError):
    """Requested date is a holiday."""


class ClosedDayError(SchedulerError):
    """Business is closed on this weekday."""


class OutsideWorkingHoursError(SchedulerError):
    """Time is not a valid slot start inside working hours."""


class SlotConflictError(SchedulerError):
    """Slot overlaps an existing booking (including buffer)."""

    def __init__(self, message: str, conflicting_booking_id: str):
        super().__init__(message)
        self.conflicting_booking_id = conflicting_booking_id


class BookingNotFoundError(SchedulerError):
    """Booking id does not exist."""