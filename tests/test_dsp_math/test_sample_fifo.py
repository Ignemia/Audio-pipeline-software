"""SampleFifo and the hop framers on it: order, capacity and failures."""

import numpy as np
import pytest

from src.dsp_math import (
    AudioHopFramer,
    MonoHopFramer,
    ResampledHopSource,
    SampleFifo,
    StreamingResampler,
)

HOP = 160


class TestSampleFifo:
    """Samples keep their order around the end of the ring; a failure never looks like "empty"."""

    def test_order_survives_the_end_of_the_ring(self) -> None:
        """Blocks of 5 through a ring of 8 come out as they went in."""
        try:
            fifo = SampleFifo(6)
            source = np.arange(50, dtype=np.float32)
            heard = np.zeros(50, dtype=np.float32)
            for start in range(0, 50, 5):
                assert fifo.m_write(source[start : start + 5], 5) == 5
                assert fifo.m_read(heard[start : start + 5], 5) == 5
            np.testing.assert_array_equal(heard, source)
        except Exception:
            raise
        finally:
            pass

    def test_a_full_queue_takes_only_what_fits(self) -> None:
        """The newest samples are refused, the queued ones stay; clearing can leave silence."""
        try:
            fifo = SampleFifo(8)
            assert fifo.m_write(np.arange(10, dtype=np.float32), 10) == 8
            assert fifo.m_write(np.ones(1, np.float32), 1) == 0
            out = np.full(10, 9.0, dtype=np.float32)
            assert fifo.m_read(out, 10) == 8
            np.testing.assert_array_equal(out[:8], np.arange(8))
            assert fifo.m_clear(silence=3) and fifo.m_queued() == 3
            assert fifo.m_read(out, 10) == 3 and not out[:3].any()
        except Exception:
            raise
        finally:
            pass

    def test_a_too_short_output_raises_and_keeps_the_hop(self) -> None:
        """A loop over the hops would never end if this looked like "no hop there"."""
        try:
            short, whole = np.zeros(HOP - 1, np.float32), np.zeros(HOP, np.float32)
            mono, pair = MonoHopFramer(HOP), AudioHopFramer(hop_size=HOP)
            mono.m_push(np.ones(HOP, np.float32), HOP)
            pair.m_push_pair(np.ones(HOP, np.float32), np.ones(HOP, np.float32), HOP)
            with pytest.raises(RuntimeError):
                mono.m_pop_hop(short)
            with pytest.raises(RuntimeError):
                pair.m_pop_hop_pair(whole, short)
            assert mono.m_pop_hop(whole) and pair.m_pop_hop_pair(whole, whole)
            assert not mono.m_pop_hop(short) and not pair.m_pop_hop_pair(whole, short)
        except Exception:
            raise
        finally:
            pass

    def test_the_worker_chain_reports_a_too_short_hop_buffer(self) -> None:
        """The model worker sees an error instead of a block without hops."""
        try:
            resampler = StreamingResampler()
            assert resampler.m_configure(16000, 16000).m_is_ok()
            source = ResampledHopSource(resampler, MonoHopFramer(HOP))
            with pytest.raises(RuntimeError):
                list(source.m_hops(np.ones(HOP, np.float32), np.zeros(HOP - 1, np.float32)))
        except Exception:
            raise
        finally:
            pass
