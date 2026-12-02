from datetime import date

from slot_scheduler import IndianHolidays


def test_fixed_holidays_work_for_any_year():
    holidays = IndianHolidays()
    for year in (2024, 2026, 2040, 2099):
        assert holidays[date(year, 1, 26)] == "Republic Day"
        assert date(year, 12, 25) in holidays


def test_diwali_listed_years_and_custom_extra():
    holidays = IndianHolidays(extra={date(2027, 3, 22): "Holi"})
    assert holidays[date(2026, 11, 8)] == "Diwali (Lakshmi Puja)"
    assert holidays[date(2029, 11, 5)] == "Diwali (Lakshmi Puja)"
    assert holidays[date(2027, 3, 22)] == "Holi"


def test_ordinary_day_is_not_a_holiday():
    holidays = IndianHolidays()
    assert date(2026, 12, 2) not in holidays
    assert holidays.get(date(2026, 12, 2)) is None