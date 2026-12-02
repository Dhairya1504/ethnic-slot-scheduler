"""Slot generation from working hours, holidays and buffer."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional

from .config import SchedulerConfig


@dataclass(frozen=True)
class Slot:
    start: datetime  # timezone-aware
    end: datetime


def generate_slots(
    config: SchedulerConfig, day: date, now: Optional[datetime] = None
) -> List[Slot]:
    """
    All bookable-grid slots for a local calendar `day`.
    Returns [] on holidays and closed weekdays. If `now` is given, slots starting
    before now + min_lead_minutes are removed.
    """
    if day in config.holidays:
        return []
    hours = config.working_hours.get(day.weekday())
    if hours is None:
        return []

    tz = config.timezone
    cursor = datetime.combine(day, hours.open, tzinfo=tz)
    closing = datetime.combine(day, hours.close, tzinfo=tz)
    length = timedelta(minutes=config.slot_minutes)
    step = length + timedelta(minutes=config.buffer_minutes)

    slots = []
    while cursor + length <= closing:
        slots.append(Slot(cursor, cursor + length))
        cursor += step

    if now is not None:
        earliest = now + timedelta(minutes=config.min_lead_minutes)
        slots = [s for s in slots if s.start >= earliest]
    return slots