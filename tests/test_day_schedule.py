from datetime import date, timedelta

PHONE = "9876543210"


def statuses(schedule):
    return [row.status for row in schedule.slots]


def test_past_date_shows_timetable_marked_passed(service):
    schedule = service.day_schedule(date(2026, 11, 30))  # Monday before "now"
    assert schedule.code == "past"
    assert len(schedule.slots) == 13
    assert set(statuses(schedule)) == {"passed"}
    assert "30/11/2026" in schedule.message


def test_future_working_day_is_open(service):
    schedule = service.day_schedule(date(2026, 12, 2))
    assert schedule.code == "open"
    assert statuses(schedule) == ["available"] * 13


def test_today_hides_slots_inside_lead_time(service):
    # now = 10:00, lead 60 min -> 10:00 and 10:40 passed, 11:20 available
    schedule = service.day_schedule(date(2026, 12, 1))
    assert schedule.code == "open"
    assert statuses(schedule)[:3] == ["passed", "passed", "available"]


def test_holiday_names_the_holiday(service):
    schedule = service.day_schedule(date(2026, 12, 25))
    assert schedule.code == "holiday"
    assert schedule.slots == []
    assert "Christmas" in schedule.message and "25/12/2026" in schedule.message


def test_sunday_is_closed(service):
    schedule = service.day_schedule(date(2026, 12, 6))
    assert schedule.code == "closed" and schedule.slots == []


def test_far_future_holiday_is_recognised(service):
    assert service.day_schedule(date(2040, 1, 26)).code == "holiday"


def test_far_future_working_day_has_slots(service):
    day = date(2045, 3, 13)
    while day.weekday() != 0:  # find a Monday
        day += timedelta(days=1)
    schedule = service.day_schedule(day)
    assert schedule.code == "open" and len(schedule.slots) == 13


def test_booked_slot_is_marked_booked(service):
    service.book("A", PHONE, service.available_slots(date(2026, 12, 2))[2].start)
    schedule = service.day_schedule(date(2026, 12, 2))
    assert statuses(schedule)[2] == "booked"
    assert statuses(schedule).count("available") == 12


def test_fully_booked_day(service):
    for slot in service.available_slots(date(2026, 12, 2)):
        service.book("A", PHONE, slot.start)
    schedule = service.day_schedule(date(2026, 12, 2))
    assert schedule.code == "full"
    assert set(statuses(schedule)) == {"booked"}
    assert "02/12/2026" in schedule.message