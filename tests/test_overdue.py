"""Tests for reviews made after a long break."""

import datetime
from collections.abc import Callable

import pytest

from spacedreppy import FSRSScheduler, LeitnerScheduler, SM2Scheduler, SpacedRepetitionScheduler

Scheduler = Callable[[], SpacedRepetitionScheduler]

# (scheduler factory, result that gives a one-day interval)
scheduler_factories: list[tuple[Scheduler, int]] = [
    (SM2Scheduler, 0),
    (LeitnerScheduler, 0),
    (FSRSScheduler, 1),
]

# (scheduler factory, first result, later result, days after the first due date)
# Each combination makes the anchored cadence land exactly on attempted_at.
equality_cases: list[tuple[Scheduler, int, int, int]] = [
    (SM2Scheduler, 4, 4, 6),
    (LeitnerScheduler, 1, 1, 7),
    (FSRSScheduler, 3, 1, 1),
]


def _utc(year: int, month: int, day: int) -> datetime.datetime:
    return datetime.datetime(year=year, month=month, day=day, tzinfo=datetime.UTC)


@pytest.mark.parametrize("scheduler_type, result", scheduler_factories)
def test_next_due_after_a_long_break(scheduler_type: Scheduler, result: int) -> None:
    scheduler = scheduler_type()
    scheduler.compute_next_due_interval(_utc(2026, 1, 1), result)

    resumed_at = _utc(2026, 1, 31)
    due, interval = scheduler.compute_next_due_interval(resumed_at, result)

    assert interval == datetime.timedelta(days=1)
    assert due == resumed_at + interval
    assert scheduler.due_timestamp == due
    assert scheduler.interval_td == interval


@pytest.mark.parametrize(
    "scheduler_type, result",
    [(SM2Scheduler, 5), (LeitnerScheduler, 1), (FSRSScheduler, 3)],
)
def test_cadence_is_kept_when_the_anchored_due_date_is_in_the_future(
    scheduler_type: Scheduler, result: int
) -> None:
    scheduler = scheduler_type()
    first_due, _ = scheduler.compute_next_due_interval(
        _utc(2026, 1, 1), 4 if scheduler_type is SM2Scheduler else 1
    )

    # A day late, but the original cadence still lands in the future.
    attempted_at = first_due + datetime.timedelta(days=1)
    due, interval = scheduler.compute_next_due_interval(attempted_at, result)

    assert due == first_due + interval
    assert due > attempted_at


@pytest.mark.parametrize("scheduler_type, first_result, later_result, days", equality_cases)
def test_cadence_is_kept_when_the_anchored_due_date_is_the_attempt(
    scheduler_type: Scheduler, first_result: int, later_result: int, days: int
) -> None:
    scheduler = scheduler_type()
    first_due, _ = scheduler.compute_next_due_interval(_utc(2026, 1, 1), first_result)
    attempted_at = first_due + datetime.timedelta(days=days)

    # The anchored due date is exactly attempted_at, so either anchor agrees.
    due, interval = scheduler.compute_next_due_interval(attempted_at, later_result)

    assert due == attempted_at
    assert interval >= datetime.timedelta(days=1)


@pytest.mark.parametrize("scheduler_type, result", scheduler_factories)
def test_review_after_the_fallback_continues_from_the_new_due_date(
    scheduler_type: Scheduler, result: int
) -> None:
    scheduler = scheduler_type()
    scheduler.compute_next_due_interval(_utc(2026, 1, 1), result)
    resumed_at = _utc(2026, 1, 31)
    resumed_due, _ = scheduler.compute_next_due_interval(resumed_at, result)

    due, interval = scheduler.compute_next_due_interval(resumed_due, result)

    assert due == resumed_due + interval
    assert due > resumed_due
    assert scheduler.due_timestamp == due
