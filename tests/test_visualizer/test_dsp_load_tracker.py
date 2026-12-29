"""DspLoadTracker: headroom, missed deadlines and the slowest block of two windows."""

from src.visualizer.dsp_load_tracker import DspLoadTracker
from src.visualizer.telemetry_constants import TelemetryConstants

DEADLINE_US = 1000.0
WINDOW_NS = TelemetryConstants.MAX_WINDOW_NS


class TestDspLoadTracker:
    """Times are given, no clock is read."""

    def test_deadline_is_the_length_of_the_block(self) -> None:
        """480 samples at 48 kHz are 10 ms."""
        try:
            assert DspLoadTracker.s_DeadlineUs(480, 48000) == 10_000.0
        except Exception:
            raise
        finally:
            pass

    def test_headroom_and_misses(self) -> None:
        """A late block counts once and leaves no headroom, not a negative one."""
        try:
            load = DspLoadTracker()
            assert load.m_get_headroom_pct() == 0.0
            assert load.m_add_block(250.0, DEADLINE_US, WINDOW_NS)
            assert load.m_get_headroom_pct() == 75.0
            assert not load.m_add_block(1500.0, DEADLINE_US, WINDOW_NS + 1)
            assert load.m_get_headroom_pct() == 0.0 and load.m_get_miss_count() == 1
            assert load.m_reset() and load.m_get_miss_count() == 0 and load.m_get_max_us() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_the_slowest_block_stays_for_one_more_window(self) -> None:
        """A short peak is still shown after the window changed, then forgotten."""
        try:
            load = DspLoadTracker()
            for windows, block_us, slowest_us in (
                (1, 900.0, 900.0),
                (2, 100.0, 900.0),
                (3, 200.0, 200.0),
                (6, 50.0, 50.0),
            ):
                load.m_add_block(block_us, DEADLINE_US, windows * WINDOW_NS)
                assert load.m_get_max_us() == slowest_us, windows
        except Exception:
            raise
        finally:
            pass
