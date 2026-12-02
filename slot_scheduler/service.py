"""Booking service: validation, conflict detection, cancellation, day schedules."""
import re
import threading
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Callable, List, Optional

from .config import SchedulerConfig
from .conflicts import windows_conflict
from .errors import (
    BookingNotFoundError, ClosedDayError, HolidayError, InvalidInputError,
    OutsideWorkingHoursError, PastSlotError, SlotConflictError,
)
from .locale_in import (
    format_date, format_datetime, format_inr_paise, format_time, format_time_range,
)
from .slots import Slot, generate_slots

_PHONE_RE = re.compile(r"^(\+91)?[6-9]\d{9}$")


@dataclass(frozen=True)
class Booking:
    booking_id: str
    customer_name: str
    customer_phone: str
    start: datetime
    end: datetime
    fee_paise: int

    def summary(self) -> str:
        return (
            f"{self.booking_id}: {self.customer_name} on {format_date(self.start)}, "
            f"{format_time_range(self.start, self.end)} IST | Fee {format_inr_paise(self.fee_paise)}"
        )


@dataclass(frozen=True)
class DaySlot:
    slot: Slot
    status: str  # "available" | "booked" | "passed"


@dataclass(frozen=True)
class DaySchedule:
    day: date
    code: str  # "open" | "full" | "past" | "holiday" | "closed"
    message: str
    slots: List[DaySlot]


class BookingService:
    def __init__(
        self,
        config: Optional[SchedulerConfig] = None,
        clock: Optional[Callable[[], datetime]] = None,
    ):
        self._config = config or SchedulerConfig()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._bookings: dict = {}
        self._counter = 0
        self._lock = threading.Lock()

    # ---------- queries ----------
    def available_slots(self, day: date) -> List[Slot]:
        """Grid slots for `day` that are in the future and don't clash with any booking."""
        candidates = generate_slots(self._config, day, now=self._clock())
        existing = self._snapshot()
        return [s for s in candidates if not self._find_conflict(s.start, s.end, existing)]

    def day_schedule(self, day: date) -> DaySchedule:
        """Full timetable for ANY date, with a status per slot and a reason when empty."""
        cfg = self._config
        now = self._clock()
        today = now.astimezone(cfg.timezone).date()

        if day in cfg.holidays:
            return DaySchedule(day, "holiday",
                               f"We are closed on {format_date(day)} for {cfg.holidays[day]}.", [])
        if cfg.working_hours.get(day.weekday()) is None:
            return DaySchedule(day, "closed",
                               f"We are closed on {day.strftime('%A')}s. Please choose another day.", [])

        earliest = now + timedelta(minutes=cfg.min_lead_minutes)
        existing = self._snapshot()
        rows = []
        for slot in generate_slots(cfg, day):
            if slot.start < earliest:
                status = "passed"
            elif self._find_conflict(slot.start, slot.end, existing):
                status = "booked"
            else:
                status = "available"
            rows.append(DaySlot(slot, status))

        if day < today:
            return DaySchedule(day, "past",
                               f"{format_date(day)} is in the past. Showing the regular timetable "
                               f"for reference; it cannot be booked.", rows)
        if any(r.status == "available" for r in rows):
            return DaySchedule(day, "open", "", rows)
        if day == today:
            return DaySchedule(day, "full",
                               f"No slots left today: all are booked or inside the "
                               f"{cfg.min_lead_minutes}-minute notice period. Try tomorrow.", rows)
        return DaySchedule(day, "full",
                           f"All slots on {format_date(day)} are booked. Please choose another date.",
                           rows)

    def bookings_for_day(self, day: date) -> List[Booking]:
        tz = self._config.timezone
        found = [b for b in self._snapshot() if b.start.astimezone(tz).date() == day]
        return sorted(found, key=lambda b: b.start)

    # ---------- commands ----------
    def book(self, customer_name: str, customer_phone: str, start: datetime) -> Booking:
        name = (customer_name or "").strip()
        if not name:
            raise InvalidInputError("Customer name is required.")
        phone = re.sub(r"[\s-]", "", customer_phone or "")  # drop spaces and hyphens
        if not _PHONE_RE.match(phone):
            raise InvalidInputError(
                "Enter a valid Indian mobile number (10 digits starting 6-9, optional +91)."
            )
        if not isinstance(start, datetime) or start.tzinfo is None:
            raise InvalidInputError(
                "Slot time must include a timezone (e.g. IST, +05:30). Naive times are rejected."
            )

        cfg = self._config
        local_start = start.astimezone(cfg.timezone)
        day = local_start.date()
        now = self._clock()

        self._check_time_rules(local_start, day, now)

        end = local_start + timedelta(minutes=cfg.slot_minutes)
        with self._lock:  # check + insert must be atomic
            conflict = self._find_conflict(local_start, end, list(self._bookings.values()))
            if conflict:
                raise SlotConflictError(
                    f"Slot {format_date(local_start)} {format_time_range(local_start, end)} IST "
                    f"is not available: it clashes with booking {conflict.booking_id} "
                    f"({format_time_range(conflict.start, conflict.end)} IST plus a "
                    f"{cfg.buffer_minutes}-minute buffer). Please pick another slot.",
                    conflicting_booking_id=conflict.booking_id,
                )
            self._counter += 1
            booking = Booking(
                booking_id=f"BK-{self._counter:04d}",
                customer_name=name,
                customer_phone=phone,
                start=local_start,
                end=end,
                fee_paise=cfg.fee_paise,
            )
            self._bookings[booking.booking_id] = booking
            return booking

    def cancel(self, booking_id: str) -> Booking:
        with self._lock:
            booking = self._bookings.pop(booking_id, None)
        if booking is None:
            raise BookingNotFoundError(f"No booking found with id '{booking_id}'.")
        return booking

    # ---------- internals ----------
    def _snapshot(self) -> List[Booking]:
        with self._lock:
            return list(self._bookings.values())

    def _check_time_rules(self, local_start: datetime, day: date, now: datetime) -> None:
        cfg = self._config
        if local_start <= now:
            raise PastSlotError(
                f"{format_datetime(local_start)} has already passed. Please choose a future slot."
            )
        if local_start < now + timedelta(minutes=cfg.min_lead_minutes):
            raise PastSlotError(
                f"Bookings need at least {cfg.min_lead_minutes} minutes' notice. "
                f"Earliest possible time right now is "
                f"{format_datetime(now + timedelta(minutes=cfg.min_lead_minutes))}."
            )
        if day in cfg.holidays:
            raise HolidayError(
                f"We are closed on {format_date(day)} for {cfg.holidays[day]}. "
                f"Please choose another date."
            )
        hours = cfg.working_hours.get(day.weekday())
        if hours is None:
            raise ClosedDayError(
                f"We are closed on {local_start.strftime('%A')}s ({format_date(day)})."
            )
        valid_starts = {s.start for s in generate_slots(cfg, day)}
        if local_start not in valid_starts:
            raise OutsideWorkingHoursError(
                f"{format_time(local_start)} is not a valid slot start on {format_date(day)}. "
                f"Working hours are {hours.open.strftime('%I:%M %p')}–"
                f"{hours.close.strftime('%I:%M %p')} IST; "
                f"slots are {cfg.slot_minutes} min with a {cfg.buffer_minutes} min buffer "
                f"(see available_slots for exact start times)."
            )

    def _find_conflict(self, start, end, existing) -> Optional[Booking]:
        buffer = timedelta(minutes=self._config.buffer_minutes)
        for booking in existing:
            if windows_conflict(start, end, booking.start, booking.end, buffer):
                return booking
        return None