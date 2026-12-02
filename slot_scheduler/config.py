"""Business configuration: hours, slot length, buffer, holidays."""
from dataclasses import dataclass, field
from datetime import date, time
from typing import Any, Dict, Mapping, Optional
from zoneinfo import ZoneInfo

from .locale_in import IST


@dataclass(frozen=True)
class WorkingHours:
    open: time
    close: time

    def __post_init__(self):
        if self.close <= self.open:
            raise ValueError("Closing time must be after opening time")


def default_working_hours() -> dict:
    """Mon-Sat 10:00-19:00, Sunday closed (weekday(): Monday=0 ... Sunday=6)."""
    hours = WorkingHours(time(10, 0), time(19, 0))
    return {day: hours for day in range(0, 6)}


class IndianHolidays:
    """
    Holiday calendar that answers for ANY year.
    - Fixed-date national holidays repeat every year.
    - Diwali (Lakshmi Puja) moves every year, so it is a lookup table (2025-2030).
    - `extra` lets you add your own dates, e.g. {date(2027, 3, 14): "Holi"}.
    Supports `day in holidays`, `holidays[day]` and `holidays.get(day)`.
    """

    FIXED = {
        (1, 26): "Republic Day",
        (8, 15): "Independence Day",
        (10, 2): "Gandhi Jayanti",
        (12, 25): "Christmas",
    }
    DIWALI = {
        2025: date(2025, 10, 21),
        2026: date(2026, 11, 8),
        2027: date(2027, 10, 29),
        2028: date(2028, 10, 17),
        2029: date(2029, 11, 5),
        2030: date(2030, 10, 26),
    }

    def __init__(self, extra: Optional[Dict[date, str]] = None):
        self._extra = dict(extra or {})

    def get(self, day: date, default: Any = None) -> Any:
        if day in self._extra:
            return self._extra[day]
        if self.DIWALI.get(day.year) == day:
            return "Diwali (Lakshmi Puja)"
        return self.FIXED.get((day.month, day.day), default)

    def __contains__(self, day: date) -> bool:
        return self.get(day) is not None

    def __getitem__(self, day: date) -> str:
        name = self.get(day)
        if name is None:
            raise KeyError(day)
        return name


@dataclass(frozen=True)
class SchedulerConfig:
    timezone: ZoneInfo = IST
    working_hours: Mapping[int, WorkingHours] = field(default_factory=default_working_hours)
    slot_minutes: int = 30
    buffer_minutes: int = 10
    holidays: Any = field(default_factory=IndianHolidays)  # IndianHolidays or a plain dict
    min_lead_minutes: int = 60
    fee_paise: int = 49900  # ₹499.00

    def __post_init__(self):
        if self.slot_minutes <= 0:
            raise ValueError("slot_minutes must be positive")
        if self.buffer_minutes < 0:
            raise ValueError("buffer_minutes cannot be negative")
        if self.min_lead_minutes < 0:
            raise ValueError("min_lead_minutes cannot be negative")
        if self.fee_paise < 0:
            raise ValueError("fee_paise cannot be negative")