"""Reading in a second thread."""

import threading
import time

from tools.desktop_ui.background_reader import BackgroundReader


class TestBackgroundReader:
    """Numbers in place of files."""

    def test_newest_only(self) -> None:
        """A slow window gets the newest result once; a failed reading is said and tried again."""
        reader = BackgroundReader()
        try:
            count, five = [0], threading.Event()

            def Read() -> int:
                """Return the next number; the second time fails."""
                count[0] += 1
                if count[0] == 2:
                    raise OSError("in use")
                if count[0] >= 5:
                    five.set()
                return count[0]

            assert reader.m_newest() is None and not reader.m_hurry()
            assert reader.m_start(Read) and not reader.m_start(Read)
            end = time.monotonic() + 20.0
            while not five.is_set() and time.monotonic() < end:
                reader.m_hurry()
                time.sleep(0.005)
            assert reader.m_stop() and not reader.m_problem
            assert reader.m_newest() == count[0] >= 5
            assert reader.m_newest() is None, "it was handed over already"
        except Exception:
            raise
        finally:
            reader.m_stop()

    def test_says_what_failed(self) -> None:
        """The reason is kept, and there is news of it."""
        try:
            told = threading.Event()
            reader = BackgroundReader(told.set)
            reader.m_start(lambda: int("no number"))
            assert told.wait(20.0) and reader.m_stop()
            assert reader.m_problem.startswith("ValueError") and reader.m_newest() is None
        except Exception:
            raise
        finally:
            pass
