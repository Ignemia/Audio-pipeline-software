"""Unit tests for RuntimeLogBuffer (RAM storage, staging during writes, capacity, retry)."""

import threading

from src.diagnostics import RuntimeEventCategory, RuntimeLogBuffer
from src.dsp_core import DspLogSeverity


class TestRuntimeLogBuffer:
    """T-4003-19 / 20 / 21: staging scheme, time order, retry and capacity."""

    @staticmethod
    def c_Add(buf: RuntimeLogBuffer, severity: DspLogSeverity, text: str) -> bool:
        """Append one record with fixed metadata."""
        try:
            return buf.m_append(severity, RuntimeEventCategory.GENERAL, "t", "m:1 f", text, {}, ())
        except Exception:
            return False
        finally:
            pass

    def test_records_during_write_are_staged_then_kept_in_time_order(self) -> None:
        """Appends during a write go to staging and are written next, in time order, none lost."""
        try:
            log_buffer = RuntimeLogBuffer()
            written: list[str] = []
            stop = threading.Event()

            def producer(tag: str) -> None:
                """Append 5,000 tagged INFO records into the log buffer."""
                for record_index in range(5000):
                    self.c_Add(log_buffer, DspLogSeverity.INFO, f"{tag}-{record_index}")

            threads = [
                threading.Thread(target=producer, args=(f"p{thread_index}",))
                for thread_index in range(4)
            ]
            for producer_thread in threads:
                producer_thread.start()
            while (
                any(producer_thread.is_alive() for producer_thread in threads)
                or log_buffer.m_get_counts()[0] + log_buffer.m_get_counts()[1]
            ):
                batch = log_buffer.m_begin_drain()
                keys = [record.m_sort_key() for record in batch]
                assert keys == sorted(keys)
                written.extend(record.m_message for record in batch)
                log_buffer.m_end_drain(True)
                if stop.is_set():
                    break
            assert len(written) == 20000
            assert len(set(written)) == 20000
            for tag in ("p0", "p1", "p2", "p3"):
                own = [int(w.split("-")[1]) for w in written if w.startswith(tag)]
                assert own == sorted(own)
        except Exception:
            raise
        finally:
            pass

    def test_failed_write_keeps_batch_for_retry(self) -> None:
        """m_end_drain(False) keeps the batch ahead of staging; the next sync writes both once."""
        try:
            log_buffer = RuntimeLogBuffer()
            self.c_Add(log_buffer, DspLogSeverity.INFO, "first")
            batch = log_buffer.m_begin_drain()
            assert [record.m_message for record in batch] == ["first"]
            self.c_Add(log_buffer, DspLogSeverity.INFO, "second")
            assert log_buffer.m_get_counts() == (1, 1, 0)
            assert log_buffer.m_end_drain(False) == 0
            retry = log_buffer.m_begin_drain()
            assert [record.m_message for record in retry] == ["first", "second"]
            assert log_buffer.m_end_drain(True) == 2
            assert log_buffer.m_get_counts() == (0, 0, 0)
        except Exception:
            raise
        finally:
            pass

    def test_partly_written_batch_is_not_written_again(self) -> None:
        """Only the records that did not reach the file come back with the next sync."""
        try:
            log_buffer = RuntimeLogBuffer()
            self.c_Add(log_buffer, DspLogSeverity.INFO, "first")
            self.c_Add(log_buffer, DspLogSeverity.INFO, "second")
            log_buffer.m_begin_drain()
            self.c_Add(log_buffer, DspLogSeverity.INFO, "third")
            assert log_buffer.m_end_drain(False, 1) == 1
            retry = log_buffer.m_begin_drain()
            assert [record.m_message for record in retry] == ["second", "third"]
        except Exception:
            raise
        finally:
            pass

    def test_errors_have_a_hard_limit_that_drops_the_oldest(self) -> None:
        """A disk that stays full must not take all the memory; the newest errors stay."""
        try:
            buf = RuntimeLogBuffer(capacity=2, early_threshold=100, error_reserve=1)
            for number in range(5):
                assert self.c_Add(buf, DspLogSeverity.ERROR, f"e{number}")
            assert [record.m_message for record in buf.m_begin_drain()] == ["e2", "e3", "e4"]
            for number in range(5, 9):
                assert self.c_Add(buf, DspLogSeverity.CRITICAL, f"e{number}")
            buf.m_end_drain(False)
            assert [record.m_message for record in buf.m_begin_drain()] == ["e6", "e7", "e8"]
            assert buf.m_get_counts()[2] == 6
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_write_waits_for_the_interval(self) -> None:
        """Else each new entry of a full buffer starts the whole failing write once more."""
        try:
            buf = RuntimeLogBuffer(capacity=10, early_threshold=1)
            assert self.c_Add(buf, DspLogSeverity.ERROR, "a") and buf.m_is_flush_due()
            buf.m_begin_drain()
            buf.m_end_drain(False)
            assert self.c_Add(buf, DspLogSeverity.ERROR, "b") and not buf.m_is_flush_due()
            buf.m_begin_drain()
            buf.m_end_drain(True)
            assert self.c_Add(buf, DspLogSeverity.ERROR, "c") and buf.m_is_flush_due()
        except Exception:
            raise
        finally:
            pass

    def test_capacity_drops_non_errors_only(self) -> None:
        """At capacity DEBUG/INFO/WARNING are dropped and counted; ERROR/CRITICAL still accepted."""
        try:
            buf = RuntimeLogBuffer(capacity=3, early_threshold=2)
            assert self.c_Add(buf, DspLogSeverity.INFO, "a")
            assert not buf.m_is_flush_due()
            assert self.c_Add(buf, DspLogSeverity.INFO, "b")
            assert buf.m_is_flush_due()
            assert self.c_Add(buf, DspLogSeverity.DEBUG, "c")
            assert not self.c_Add(buf, DspLogSeverity.WARNING, "dropped")
            assert not self.c_Add(buf, DspLogSeverity.DEBUG, "dropped2")
            assert self.c_Add(buf, DspLogSeverity.ERROR, "kept-error")
            assert self.c_Add(buf, DspLogSeverity.CRITICAL, "kept-critical")
            buffered, _staged, dropped = buf.m_get_counts()
            assert buffered == 5
            assert dropped == 2
        except Exception:
            raise
        finally:
            pass
