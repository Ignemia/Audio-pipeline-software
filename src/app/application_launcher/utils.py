"""Helper functions of the application launcher."""

import gc


def App_Freeze_Startup_Heap() -> bool:
    """Collect once, then set the start-up objects aside from the garbage collector.

    Later full collections no longer walk them, so they hold up the audio thread for less time.
    The collector's thresholds stay as they are. Only the first call in a process does anything.
    """
    try:
        if gc.get_freeze_count() > 0:
            return False
        gc.collect()
        gc.freeze()
        return True
    except Exception:
        return False
    finally:
        pass
