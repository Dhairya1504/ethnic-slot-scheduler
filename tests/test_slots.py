from datetime import date, timedelta

from slot_scheduler import SchedulerConfig, generate_slots
from tests.conftest import ist

WED = date(2026, 12, 2)
SUN = date(2026, 12, 6)
CHRISTMAS = date(2026, 12, 25)


def test_regular_day_has_13_slots(config):
    slots = generate_slots(config, WED)
    assert len(slots) == 13
    assert slots[0].start == ist(2026, 12, 2, 10, 0)
    assert slots[-1].start == ist(2026, 12, 2, 18, 0)


def test_slots_respect_buffer_step(config):
    slots = generate_slots(config, WED)
    gaps = {slots[i + 1].start - slots[i].start for i in range(len(slots) - 1)}
    assert gaps == {timedelta(minutes=40)}


def test_last_slot_never_overruns_closing(config):
    assert all(s.end <= ist(2026, 12, 2, 19, 0) for s in generate_slots(config, WED))


def test_slot_ending_exactly_at_closing_is_included():
    cfg = SchedulerConfig(slot_minutes=60, buffer_minutes=0)
    slots = generate_slots(cfg, WED)
    assert slots[-1].end == ist(2026, 12, 2, 19, 0)
    assert len(slots) == 9


def test_sunday_has_no_slots(config):
    assert generate_slots(config, SUN) == []


def test_holiday_has_no_slots(config):
    assert generate_slots(config, CHRISTMAS) == []


def test_slots_are_in_ist_offset(config):
    assert generate_slots(config, WED)[0].start.utcoffset() == timedelta(hours=5, minutes=30)


def test_lead_time_hides_near_slots(config):
    now = ist(2026, 12, 2, 10, 5)  # +60 min lead -> 11:05 -> first grid slot is 11:20
    slots = generate_slots(config, WED, now=now)
    assert slots[0].start == ist(2026, 12, 2, 11, 20)