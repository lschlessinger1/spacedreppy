from abc import ABC, abstractmethod
from datetime import datetime, timedelta


class SpacedRepetitionScheduler(ABC):
    def __init__(self, interval: int) -> None:
        self.interval = interval
        self.interval_td: timedelta | None = None
        self.due_timestamp: datetime | None = None

    def compute_next_due_interval(
        self, attempted_at: datetime, result: int
    ) -> tuple[datetime, timedelta]:
        """Calculate the next due timestamp and interval.

        The next due timestamp normally follows on from the previous due
        timestamp, preserving the review cadence. When a review is late
        enough that this cadence would put the next due timestamp before
        the attempt itself, the interval is counted from ``attempted_at``
        instead so the card is not immediately due again.
        """
        due_timestamp, interval_td = self._compute_next_due_interval(attempted_at, result)
        if due_timestamp < attempted_at:
            due_timestamp = attempted_at + interval_td
        self.due_timestamp = due_timestamp
        self.interval_td = interval_td
        return self.due_timestamp, self.interval_td

    @abstractmethod
    def _compute_next_due_interval(
        self, attempted_at: datetime, result: int
    ) -> tuple[datetime, timedelta]:
        """Calculate the next due timestamp and interval."""
