"""Memory that code of the audio thread takes, even when it gives it back at once."""

import tracemalloc
from collections.abc import Callable


class AllocationMeter:
    """Looks at the peak: the difference of two snapshots does not show a freed copy."""

    ROUNDS: int = 3

    @staticmethod
    def s_PeakBytes(run_block: Callable[[], object], repeats: int) -> int:
        """Return the bytes that repeats calls hold at the same time, above the level before.

        Give the block at least 4,096 samples, so that one copy stands out from the small
        objects of the interpreter. The lowest of several rounds counts: an allocation of the
        code is in every round, one of another thread is not.
        """
        was_tracing = tracemalloc.is_tracing()
        try:
            if not was_tracing:
                tracemalloc.start()
            peaks: list[int] = []
            for _ in range(AllocationMeter.ROUNDS):
                tracemalloc.reset_peak()
                before = tracemalloc.get_traced_memory()[0]
                for _ in range(repeats):
                    run_block()
                peaks.append(tracemalloc.get_traced_memory()[1] - before)
            return min(peaks)
        except Exception:
            raise
        finally:
            if not was_tracing:
                tracemalloc.stop()
