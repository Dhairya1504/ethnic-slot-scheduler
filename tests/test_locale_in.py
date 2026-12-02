from datetime import date, datetime, timezone

import pytest

from slot_scheduler.locale_in import (
    format_date, format_datetime, format_inr_paise, format_inr_short,
    format_number, parse_date,
)


def test_lakh_crore_grouping():
    assert format_inr_paise(99900) == "₹999.00"
    assert format_inr_paise(100000) == "₹1,000.00"
    assert format_inr_paise(10000000) == "₹1,00,000.00"
    assert format_inr_paise(1234567890) == "₹1,23,45,678.90"


def test_negative_amount():
    assert format_inr_paise(-150050) == "-₹1,500.50"


def test_compact_lakh_and_crore():
    assert format_inr_short(25000000) == "₹2.50 L"
    assert format_inr_short(1500000000) == "₹1.50 Cr"
    assert format_inr_short(49900) == "₹499.00"


def test_number_grouping():
    assert format_number(1234567) == "12,34,567"
    assert format_number(-100000) == "-1,00,000"


def test_money_rejects_floats():
    with pytest.raises(TypeError):
        format_inr_paise(499.5)


def test_date_is_dd_mm_yyyy():
    assert format_date(date(2026, 12, 2)) == "02/12/2026"


def test_utc_datetime_displayed_in_ist():
    utc = datetime(2026, 12, 2, 4, 30, tzinfo=timezone.utc)
    assert format_datetime(utc) == "02/12/2026, 10:00 AM IST"


def test_parse_date_roundtrip_and_error():
    assert parse_date("02/12/2026") == date(2026, 12, 2)
    with pytest.raises(ValueError):
        parse_date("2026-12-02")