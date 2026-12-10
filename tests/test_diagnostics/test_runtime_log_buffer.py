"""Unit tests for RuntimeLogBuffer (RAM storage, staging during writes, capacity, retry)."""

import threading

from src.diagnostics import RuntimeEventCategory, RuntimeLogBuffer, RuntimeLogSeverity


class TestRuntimeLogBuffer:
    """T-4003-19 / 20 / 21: staging scheme, time order, retry and capacity."""

    @staticmethod
    def c_Add(buf: RuntimeLogBuffer, severity: RuntimeLogSeverity, text: str) -> bool:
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
            buf = RuntimeLogBuffer()
            written: list[str] = []
            stop = threading.Event()

            def producer(tag: str) -> None:
                for i in range(5000):
                    self.c_Add(buf, RuntimeLogSeverity.INFO, f"{tag}-{i}")

            threads = [threading.Thread(target=producer, args=(f"p{n}",)) for n in range(4)]
            for t in threads:
                t.start()
            while (
                any(t.is_alive() for t in threads) or buf.m_get_counts()[0] + buf.m_get_counts()[1]
            ):
                batch = buf.m_begin_drain()
                keys = [r.m_sort_key() for r in batch]
                assert keys == sorted(keys)
                written.extend(r.m_get_message() for r in batch)
                buf.m_end_drain(True)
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
            buf = RuntimeLogBuffer()
            self.c_Add(buf, RuntimeLogSeverity.INFO, "first")
            batch = buf.m_begin_drain()
            assert [r.m_get_message() for r in batch] == ["first"]
            self.c_Add(buf, RuntimeLogSeverity.INFO, "second")
            assert buf.m_get_counts() == (1, 1, 0)
            assert buf.m_end_drain(False) == 0
            retry = buf.m_begin_drain()
            assert [r.m_get_message() for r in retry] == ["first", "second"]
            assert buf.m_end_drain(True) == 2
            assert buf.m_get_counts() == (0, 0, 0)
        except Exception:
            raise
        finally:
            pass

    def test_capacity_drops_non_errors_only(self) -> None:
        """At capacity DEBUG/INFO/WARNING are dropped and counted; ERROR/CRITICAL still accepted."""
        try:
            buf = RuntimeLogBuffer(capacity=3, early_threshold=2)
            assert self.c_Add(buf, RuntimeLogSeverity.INFO, "a")
            assert not buf.m_is_flush_due()
            assert self.c_Add(buf, RuntimeLogSeverity.INFO, "b")
            assert buf.m_is_flush_due()
            assert self.c_Add(buf, RuntimeLogSeverity.DEBUG, "c")
            assert not self.c_Add(buf, RuntimeLogSeverity.WARNING, "dropped")
            assert not self.c_Add(buf, RuntimeLogSeverity.DEBUG, "dropped2")
            assert self.c_Add(buf, RuntimeLogSeverity.ERROR, "kept-error")
            assert self.c_Add(buf, RuntimeLogSeverity.CRITICAL, "kept-critical")
            buffered, _staged, dropped = buf.m_get_counts()
            assert buffered == 5
            assert dropped == 2
        except Exception:
            raise
        finally:
            pass
