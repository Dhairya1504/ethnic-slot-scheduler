from datetime import timedelta

from slot_scheduler.conflicts import windows_conflict
from tests.conftest import ist

BUF = timedelta(minutes=10)


def w(h1, m1, h2, m2):
    return ist(2026, 12, 2, h1, m1), ist(2026, 12, 2, h2, m2)


def test_identical_windows_conflict():
    assert windows_conflict(*w(10, 0, 10, 30), *w(10, 0, 10, 30), BUF)


def test_partial_overlap_conflicts():
    assert windows_conflict(*w(10, 0, 10, 30), *w(10, 15, 10, 45), BUF)


def test_containment_conflicts():
    assert windows_conflict(*w(10, 0, 11, 0), *w(10, 15, 10, 30), BUF)


def test_adjacent_inside_buffer_conflicts():
    assert windows_conflict(*w(10, 0, 10, 30), *w(10, 30, 11, 0), BUF)
    assert windows_conflict(*w(10, 0, 10, 30), *w(10, 39, 11, 9), BUF)


def test_exactly_at_buffer_boundary_is_allowed():
    assert not windows_conflict(*w(10, 0, 10, 30), *w(10, 40, 11, 10), BUF)
    assert not windows_conflict(*w(10, 40, 11, 10), *w(10, 0, 10, 30), BUF)  # symmetric


def test_zero_buffer_back_to_back_allowed():
    assert not windows_conflict(*w(10, 0, 10, 30), *w(10, 30, 11, 0), timedelta(0))