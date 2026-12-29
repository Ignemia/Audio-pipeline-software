"""The body of a thread that runs one step at a fixed rate."""

from collections.abc import Callable


class FixedRateLoop:
    """Keeps a rate, where PeriodicWorker keeps a pause between two steps."""

    @staticmethod
    def s_Run(
        run_step: Callable[[], object],
        period_s: float,
        read_clock: Callable[[], float],
        wait_for_stop: Callable[[float], bool],
    ) -> bool:
        """Step once per period until wait_for_stop(seconds to the next step) is True.

        A late step is followed by the next one at once; missed steps are not made up.
        An error of a step ends the loop and is raised with its cause.
        """
        try:
            next_due = read_clock()
            while True:
                run_step()
                next_due += period_s
                now = read_clock()
                next_due = max(next_due, now)
                if wait_for_stop(next_due - now):
                    return True
        except Exception as exc:
            raise RuntimeError("A step at a fixed rate failed") from exc
        finally:
            pass
