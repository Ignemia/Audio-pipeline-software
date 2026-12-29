"""Unit tests for ProcessLoadProbe (process CPU share and garbage-collector pauses)."""

import gc
import time

import pytest

from src.diagnostics import ProcessLoadProbe


class TestProcessLoadProbe:
    """GC pauses and CPU share are the usual hidden causes of DSP deadline misses."""

    def test_gc_pauses_are_measured_and_the_hook_is_removed_on_stop(self) -> None:
        """A forced collection shows up as a pause; stop removes the gc callback."""
        try:
            probe = ProcessLoadProbe()
            before = len(gc.callbacks)
            assert probe.m_start()
            assert probe.m_start()
            assert len(gc.callbacks) == before + 1
            probe.m_sample()
            gc.collect()
            sample = probe.m_sample()
            assert sample is not None
            assert sample.m_gc_pauses >= 1
            assert sample.m_gc_max_pause_ms >= 0.0
            assert sample.m_gc_worst_gen in (0, 1, 2)
            assert len(sample.m_gc_collections) == 3
            assert sample.m_threads >= 1
            after = probe.m_sample()
            assert after is not None and after.m_gc_pauses == 0
            assert probe.m_stop()
            assert len(gc.callbacks) == before
        except Exception:
            raise
        finally:
            pass

    def test_cpu_share_is_reported_against_one_core(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One second of processor time within two seconds is 50 percent."""
        try:
            used_s = [10.0]
            monkeypatch.setattr(time, "process_time", lambda: used_s[0])
            probe = ProcessLoadProbe()
            probe.m_sample(now_ns=1_000_000_000)
            used_s[0] = 11.0
            sample = probe.m_sample(now_ns=3_000_000_000)
            assert sample is not None
            assert sample.m_cpu_pct == 50.0
            assert probe.m_get_last() == sample
        except Exception:
            raise
        finally:
            pass
