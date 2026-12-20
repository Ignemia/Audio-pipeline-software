"""KD-018: how far a quiet voice stays below normal speech after the compressor's Basic macros."""

import numpy as np

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.compressor import CompressorNode

RATE = 48000
SPEECH_DB = -18.0
WHISPER_DB = -38.0
SECONDS = 2
BLOCK = 512
SETTLE_S = 1


class TestCompressorWhisperGap:
    """Measured with the reference chain settings (yellTame 70 %, targetVol 0 dB)."""

    @staticmethod
    def c_Voice(level_db: float) -> np.ndarray:
        """Steady voiced sound (120 Hz and 5 harmonics) at an RMS level in dBFS."""
        try:
            t = np.arange(RATE * SECONDS) / RATE
            wave = sum(np.sin(2.0 * np.pi * 120.0 * k * t) / k for k in range(1, 7))
            return (wave / np.sqrt(np.mean(wave**2)) * 10.0 ** (level_db / 20.0)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_OutDb(whisper_boost: float, x: np.ndarray) -> float:
        """RMS level in dBFS of the settled output for one whisperBoost setting."""
        try:
            node = CompressorNode(sample_rate=RATE)
            node.m_set_config_mode(NodeConfigMode.BASIC)
            batch: dict[str, object] = {
                "whisperBoost": whisper_boost,
                "yellTame": 70.0,
                "targetVol": 0.0,
            }
            assert node.m_apply_parameter_batch(batch).m_is_ok()
            starts = range(0, len(x) - BLOCK + 1, BLOCK)
            blocks = [node.m_process(x[i : i + BLOCK].copy()).copy() for i in starts]
            settled = np.concatenate(blocks)[RATE * SETTLE_S // SECONDS :]
            return float(10.0 * np.log10(np.mean(settled**2)))
        except Exception:
            raise
        finally:
            pass

    def test_whisper_boost_narrows_the_gap_but_never_closes_it(self) -> None:
        """The gap shrinks with whisperBoost; at the slider maximum a whisper is still low."""
        try:
            speech = self.c_Voice(SPEECH_DB)
            whisper = self.c_Voice(WHISPER_DB)
            gaps = {
                wb: self.c_OutDb(wb, speech) - self.c_OutDb(wb, whisper) for wb in (4.5, 7.0, 12.0)
            }
            assert gaps[4.5] > gaps[7.0] > gaps[12.0]
            assert 10.0 < gaps[7.0] < 13.0  # the reference setup, measured 11.3 dB
            assert 6.0 < gaps[12.0] < 9.0  # the slider maximum, measured 7.7 dB
        except Exception:
            raise
        finally:
            pass
