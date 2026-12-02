from datetime import datetime

import pytest

from slot_scheduler import BookingService, SchedulerConfig
from slot_scheduler.locale_in import IST

NOW = datetime(2026, 12, 1, 10, 0, tzinfo=IST)  # Tuesday 01/12/2026, 10:00 AM IST


def ist(y, m, d, hh=0, mm=0):
    return datetime(y, m, d, hh, mm, tzinfo=IST)


@pytest.fixture
def config():
    return SchedulerConfig()


@pytest.fixture
def clock_box():
    return {"now": NOW}


@pytest.fixture
def service(config, clock_box):
    return BookingService(config, clock=lambda: clock_box["now"])