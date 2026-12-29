"""ResampledHopSource: blocks of any size become whole hops at the model rate."""

import numpy as np

from src.dsp_math import MonoHopFramer, ResampledHopSource, StreamingResampler

HOP = 160


class TestResampledHopSource:
    """Hop count, order and carry-over across blocks."""

    def test_hops_keep_order_and_carry_the_rest_to_the_next_block(self) -> None:
        """At equal rates the samples come out unchanged, one step per whole hop."""
        try:
            resampler = StreamingResampler()
            assert resampler.m_configure(16000, 16000).m_is_ok()
            source = ResampledHopSource(resampler, MonoHopFramer(HOP))
            signal = np.arange(5 * HOP, dtype=np.float32)
            hop = np.zeros(HOP, np.float32)
            per_block, heard = [], []
            for block in (signal[:100], signal[100:500], signal[500:]):
                heard_before = len(heard)
                for _ in source.m_hops(block, hop):
                    heard.append(hop.copy())
                per_block.append(len(heard) - heard_before)
            assert per_block == [0, 3, 2]
            np.testing.assert_array_equal(np.concatenate(heard), signal)
        except Exception:
            raise
        finally:
            pass

    def test_blocks_are_resampled_to_the_model_rate(self) -> None:
        """One second at 48 kHz gives 100 hops of 160 samples at 16 kHz."""
        try:
            resampler = StreamingResampler()
            assert resampler.m_configure(48000, 16000).m_is_ok()
            source = ResampledHopSource(resampler, MonoHopFramer(HOP))
            hops = source.m_hops(np.zeros(48000, np.float32), np.zeros(HOP, np.float32))
            assert len(list(hops)) == 100
        except Exception:
            raise
        finally:
            pass
