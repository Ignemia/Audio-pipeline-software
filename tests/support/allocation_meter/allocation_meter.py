"""Memory that code of the audio thread takes, even when it gives it back at once."""

import inspect
import tracemalloc
from collections.abc import Callable, Sequence
from functools import wraps

import pytest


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

    @staticmethod
    def s_PeakBytesOutside(
        run_block: Callable[[], object], known: Sequence[tuple[type, str]]
    ) -> int:
        """Return the bytes one call holds at most, not counting what the known methods take.

        known names (class, method) pairs that allocate through a library, like a SciPy filter.
        What they give back or return is part of the level that the code around them starts from.
        """
        patch = pytest.MonkeyPatch()
        try:
            window = [0, 0, 0]  # level at its start, highest peak above it, depth of known calls

            def close_window() -> bool:
                """Keep the highest peak since the window was opened."""
                window[1] = max(window[1], tracemalloc.get_traced_memory()[1] - window[0])
                return True

            def open_window() -> bool:
                """Measure from the memory that is held now."""
                tracemalloc.reset_peak()
                window[0] = tracemalloc.get_traced_memory()[0]
                return True

            def leave_out(method: Callable[..., object]) -> Callable[..., object]:
                """Close the window while the method runs."""

                @wraps(method)
                def run_unmeasured(*args: object, **named: object) -> object:
                    """Run the known method between two windows."""
                    if window[2] == 0:
                        close_window()
                    window[2] += 1
                    try:
                        return method(*args, **named)
                    except Exception:
                        raise
                    finally:
                        window[2] -= 1
                        if window[2] == 0:
                            open_window()

                return run_unmeasured

            for owner, name in known:
                is_static = isinstance(inspect.getattr_static(owner, name), staticmethod)
                wrapped = leave_out(getattr(owner, name))
                patch.setattr(owner, name, staticmethod(wrapped) if is_static else wrapped)
            peaks: list[int] = []
            tracemalloc.start()
            for _ in range(AllocationMeter.ROUNDS):
                window[1] = 0
                open_window()
                run_block()
                close_window()
                peaks.append(window[1])
            return min(peaks)
        except Exception:
            raise
        finally:
            tracemalloc.stop()
            patch.undo()
