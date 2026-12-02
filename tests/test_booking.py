import threading
from datetime import date, datetime, timezone

import pytest

from slot_scheduler import (
    BookingNotFoundError, ClosedDayError, HolidayError, InvalidInputError,
    OutsideWorkingHoursError, PastSlotError, SlotConflictError,
)
from tests.conftest import ist

PHONE = "9876543210"


def test_successful_booking_has_fee_and_indian_summary(service):
    b = service.book("Anita Rao", PHONE, ist(2026, 12, 2, 10, 0))
    assert b.booking_id == "BK-0001"
    assert "02/12/2026" in b.summary()
    assert "₹499.00" in b.summary()


def test_exact_double_booking_rejected_with_clear_message(service):
    service.book("Anita", PHONE, ist(2026, 12, 2, 10, 0))
    with pytest.raises(SlotConflictError) as exc:
        service.book("Rohan", PHONE, ist(2026, 12, 2, 10, 0))
    msg = str(exc.value)
    assert "BK-0001" in msg and "02/12/2026" in msg and "IST" in msg and "10-minute buffer" in msg
    assert exc.value.conflicting_booking_id == "BK-0001"


def test_off_grid_start_that_would_overlap_is_rejected(service):
    service.book("Anita", PHONE, ist(2026, 12, 2, 10, 0))
    with pytest.raises(OutsideWorkingHoursError):
        service.book("Rohan", PHONE, ist(2026, 12, 2, 10, 15))


def test_next_slot_exactly_after_buffer_is_allowed(service):
    service.book("Anita", PHONE, ist(2026, 12, 2, 10, 0))
    assert service.book("Rohan", PHONE, ist(2026, 12, 2, 10, 40)).booking_id == "BK-0002"


def test_boundary_last_slot_ok_and_overrun_rejected(service):
    assert service.book("A", PHONE, ist(2026, 12, 2, 18, 0))
    with pytest.raises(OutsideWorkingHoursError):
        service.book("B", PHONE, ist(2026, 12, 2, 18, 40))  # would end 19:10
    with pytest.raises(OutsideWorkingHoursError):
        service.book("C", PHONE, ist(2026, 12, 2, 19, 0))   # at closing time


def test_before_opening_rejected(service):
    with pytest.raises(OutsideWorkingHoursError):
        service.book("A", PHONE, ist(2026, 12, 2, 9, 20))


def test_holiday_rejected_with_holiday_name(service):
    with pytest.raises(HolidayError) as exc:
        service.book("A", PHONE, ist(2026, 12, 25, 11, 0))
    assert "Christmas" in str(exc.value) and "25/12/2026" in str(exc.value)


def test_diwali_holiday_rejected(service, clock_box):
    clock_box["now"] = ist(2026, 11, 1, 10, 0)  # before Diwali so it is not "in the past"
    with pytest.raises(HolidayError) as exc:
        service.book("A", PHONE, ist(2026, 11, 8, 11, 0))
    assert "Diwali" in str(exc.value)


def test_closed_sunday_rejected(service):
    with pytest.raises(ClosedDayError):
        service.book("A", PHONE, ist(2026, 12, 6, 11, 0))


def test_past_slot_rejected(service):
    with pytest.raises(PastSlotError):
        service.book("A", PHONE, ist(2026, 12, 1, 9, 0))


def test_lead_time_enforced_and_boundary_allowed(service, clock_box):
    clock_box["now"] = ist(2026, 12, 2, 9, 30)
    with pytest.raises(PastSlotError):
        service.book("A", PHONE, ist(2026, 12, 2, 10, 0))   # only 30 min notice
    assert service.book("A", PHONE, ist(2026, 12, 2, 10, 40))  # 70 min notice


def test_naive_datetime_rejected(service):
    with pytest.raises(InvalidInputError):
        service.book("A", PHONE, datetime(2026, 12, 2, 10, 0))


def test_utc_input_is_converted_to_ist(service):
    b = service.book("A", PHONE, datetime(2026, 12, 2, 4, 30, tzinfo=timezone.utc))
    assert b.start == ist(2026, 12, 2, 10, 0)


def test_utc_input_crossing_midnight_uses_ist_day(service):
    # 20:00 UTC on 01/12 == 01:30 IST on 02/12 -> outside working hours
    with pytest.raises(OutsideWorkingHoursError):
        service.book("A", PHONE, datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc))


@pytest.mark.parametrize("phone", ["12345", "5876543210", "abcdefghij", ""])
def test_invalid_phone_rejected(service, phone):
    with pytest.raises(InvalidInputError):
        service.book("A", phone, ist(2026, 12, 2, 10, 0))


def test_plus91_phone_with_spaces_accepted(service):
    b = service.book("A", "+91 98765 43210", ist(2026, 12, 2, 10, 0))
    assert b.customer_phone == "+919876543210"


def test_blank_name_rejected(service):
    with pytest.raises(InvalidInputError):
        service.book("   ", PHONE, ist(2026, 12, 2, 10, 0))


def test_available_slots_excludes_booked(service):
    before = len(service.available_slots(date(2026, 12, 2)))
    service.book("A", PHONE, ist(2026, 12, 2, 10, 0))
    after = service.available_slots(date(2026, 12, 2))
    assert len(after) == before - 1
    assert ist(2026, 12, 2, 10, 0) not in [s.start for s in after]


def test_cancel_frees_slot_for_rebooking(service):
    b = service.book("A", PHONE, ist(2026, 12, 2, 10, 0))
    service.cancel(b.booking_id)
    assert service.book("B", PHONE, ist(2026, 12, 2, 10, 0))


def test_cancel_unknown_booking(service):
    with pytest.raises(BookingNotFoundError):
        service.cancel("BK-9999")


def test_concurrent_bookings_only_one_wins(service):
    results = []

    def attempt():
        try:
            service.book("A", PHONE, ist(2026, 12, 2, 11, 20))
            results.append("ok")
        except SlotConflictError:
            results.append("conflict")

    threads = [threading.Thread(target=attempt) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 1
    assert results.count("conflict") == 19