"""Knows when a training has to end: at a time of day, or after so much training."""

import time

from tools.app_log import AppLog


class TrainingClock:
    """A limit above 0 is a moment, below 0 seconds of training, and 0 means no limit.

    Training seconds only count while every runner has its run: not while a GRU is translated for
    waiting HYBRID runners, and not while runs are starting. The end has some leeway, so that runs
    can finish: from a little before the limit nothing new starts, and a run that would be done
    soon after the limit may go on until then.
    """

    EARLY_SECONDS: float = 600.0
    EARLY_SHARE: float = 0.1  # of a short training time
    LATE_SECONDS: float = 1800.0
    LATE_SHARE: float = 0.25
    SAVE_SECONDS: float = 12.0
    HOLD_SECONDS: float = 1200.0  # a start that takes longer than this is stuck: count again
    GAP_SECONDS: float = 600.0  # a longer gap means that the computer slept
    LAST_START_SECONDS: float = 120.0  # before a moment: too late to start anything

    def __init__(self, limit: float) -> None:
        """Start at zero."""
        try:
            self.__m_moment: float = max(0.0, limit)
            self.__m_wanted: float = max(0.0, -limit)
            self.__m_early: float = min(self.EARLY_SECONDS, self.EARLY_SHARE * self.__m_wanted)
            self.__m_late: float = min(self.LATE_SECONDS, self.LATE_SHARE * self.__m_wanted)
            self.__m_trained: float = 0.0
            self.__m_held: float = 0.0
            self.__m_last: float = time.time()
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingClock") from exc
        finally:
            pass

    def m_tick(self, training: bool) -> float:
        """Count the time since the last call when all runners train; returns the seconds."""
        try:
            now = time.time()
            passed = min(self.GAP_SECONDS, max(0.0, now - self.__m_last))
            self.__m_last = now
            self.__m_held = 0.0 if training else self.__m_held + passed
            if training or self.__m_held > self.HOLD_SECONDS:
                self.__m_trained += passed
            return self.__m_trained
        except Exception as exc:
            return AppLog.s_Handled(exc, self.__m_trained)
        finally:
            pass

    def m_get_wanted(self) -> float:
        """Return the wanted seconds of training, 0 for a time of day or no limit."""
        try:
            return self.__m_wanted
        except Exception as exc:
            return AppLog.s_Handled(exc, 0.0)
        finally:
            pass

    def m_get_trained(self) -> float:
        """Return the seconds of training so far."""
        try:
            return self.__m_trained
        except Exception as exc:
            return AppLog.s_Handled(exc, 0.0)
        finally:
            pass

    def m_get_end(self) -> float:
        """Return the moment when training is expected to end, 0 for never."""
        try:
            if self.__m_wanted:
                return time.time() + max(0.0, self.__m_wanted - self.__m_trained)
            return self.__m_moment
        except Exception as exc:
            return AppLog.s_Handled(exc, 0.0)
        finally:
            pass

    def m_get_reason(self) -> str:
        """Return why runs are stopped, as shown with them."""
        try:
            if self.__m_wanted:
                return "the training time was used up"
            return "the finish time was reached"
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass

    def m_may_start(self) -> bool:
        """Return False when the time is so good as over that nothing new starts."""
        try:
            if self.__m_moment:
                return time.time() < self.__m_moment - self.LAST_START_SECONDS
            return not self.__m_wanted or self.__m_trained < self.__m_wanted - self.__m_early
        except Exception as exc:
            return AppLog.s_Handled(exc, True)
        finally:
            pass

    def m_is_too_long(self, seconds_left: float) -> bool:
        """After the training time: True for a run that would not be done within the leeway."""
        try:
            if not self.__m_wanted or self.__m_trained < self.__m_wanted:
                return False
            return self.__m_trained + seconds_left > self.__m_wanted + self.__m_late
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_is_over(self, pace: float) -> bool:
        """Return True when everything must save now; pace is the slowest generation in seconds."""
        try:
            if self.__m_wanted:
                return self.__m_trained >= self.__m_wanted + self.__m_late
            ahead = self.SAVE_SECONDS + 2.0 * pace
            return bool(self.__m_moment) and time.time() > self.__m_moment - ahead
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
