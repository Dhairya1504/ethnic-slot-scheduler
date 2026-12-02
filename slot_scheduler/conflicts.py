"""Pure conflict logic (no state), easy to unit test."""
from datetime import datetime, timedelta


def windows_conflict(
    a_start: datetime, a_end: datetime,
    b_start: datetime, b_end: datetime,
    buffer: timedelta,
) -> bool:
    """
    Each booking occupies the half-open window [start, end + buffer).
    They conflict iff those windows overlap. Touching exactly at the
    buffer boundary is NOT a conflict.
    """
    return a_start < b_end + buffer and b_start < a_end + buffer