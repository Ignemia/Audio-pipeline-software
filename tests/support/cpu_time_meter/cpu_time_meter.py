"""Processor time of a piece of code, whatever else the computer is doing."""

import time
from collections.abc import Callable


class CpuTimeMeter:
    """Counts only the time in which this thread really ran, and keeps the best round."""

    ROUNDS: int = 4
    # Windows counts in steps of 15.6 ms, so a round has to be several steps long.
    MIN_ROUND_S: float = 0.15

    @staticmethod
    def s_BestMs(run_once: Callable[[], object]) -> float:
        """Return the milliseconds that one call needs at best.

        Waiting for a processor does not count, and a round slowed down by its neighbours does
        not either: too slow code is too slow in every round.
        """
        try:
            best_s = float("inf")
            for _ in range(CpuTimeMeter.ROUNDS):
                calls = 0
                start_s = time.thread_time()
                used_s = 0.0
                while used_s < CpuTimeMeter.MIN_ROUND_S:
                    run_once()
                    calls += 1
                    used_s = time.thread_time() - start_s
                best_s = min(best_s, used_s / calls)
            return best_s * 1000.0
        except Exception:
            raise
        finally:
            pass
