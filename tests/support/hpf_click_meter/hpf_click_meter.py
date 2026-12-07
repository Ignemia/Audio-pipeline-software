"""Click metric for high-pass parameter changes: HF energy on a <=200 Hz input (audit method)."""

from collections.abc import Callable

import numpy as np
from scipy import signal


class HpfClickMeter:
    """Band-limited stimuli, block-wise processing, and HF-residual click scoring."""

    LOW_TONE_HZ: float = 40.0
    HIGH_TONE_HZ: float = 150.0
    LOW_AMP: float = 0.5
    HIGH_AMP: float = 0.3
    HF_ORDER: int = 8
    FLOOR_DBFS: float = -200.0

    @staticmethod
    def s_LowBandSignal(fs: int, count: int, phase_index: int, phases: int) -> np.ndarray:
        """Return a float32 40 + 150 Hz mix starting at phase_index/phases of a 40 Hz cycle."""
        try:
            offset = phase_index / (phases * HpfClickMeter.LOW_TONE_HZ)
            t = np.arange(count, dtype=np.float64) / fs + offset
            x = HpfClickMeter.LOW_AMP * np.sin(2.0 * np.pi * HpfClickMeter.LOW_TONE_HZ * t)
            x += HpfClickMeter.HIGH_AMP * np.sin(2.0 * np.pi * HpfClickMeter.HIGH_TONE_HZ * t)
            return x.astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RunBlocks(
        process: Callable[[np.ndarray], np.ndarray],
        x: np.ndarray,
        block: int,
        on_block: Callable[[int], bool] | None = None,
    ) -> np.ndarray:
        """Feed x through process in fixed blocks; on_block(index) runs before each block."""
        try:
            out = np.zeros(x.shape[0], dtype=np.float64)
            for i, start in enumerate(range(0, x.shape[0], block)):
                if on_block is not None:
                    on_block(i)
                chunk = np.ascontiguousarray(x[start : start + block])
                out[start : start + chunk.shape[0]] = process(chunk)
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_HfClickDbfs(y: np.ndarray, fs: int, hf_cutoff_hz: float, skip: int) -> float:
        """Peak of the >hf_cutoff_hz residual of y[skip:] in dBFS (8th-order Butterworth HPF)."""
        try:
            sos = signal.butter(HpfClickMeter.HF_ORDER, hf_cutoff_hz, "high", fs=fs, output="sos")
            hf = signal.sosfilt(sos, np.asarray(y, dtype=np.float64))[skip:]
            peak = float(np.max(np.abs(hf))) if hf.shape[0] > 0 else 0.0
            if peak <= 0.0:
                return HpfClickMeter.FLOOR_DBFS
            return float(20.0 * np.log10(peak))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AbruptSwitchReference(
        x: np.ndarray, fs: int, order: int, fc_from: float, fc_to: float, switch_at: int
    ) -> np.ndarray:
        """Unramped DF2T reference: fc_from until switch_at, then fc_to with carried state."""
        try:
            sos_a = signal.butter(order, fc_from, "high", fs=fs, output="sos")
            sos_b = signal.butter(order, fc_to, "high", fs=fs, output="sos")
            xd = np.asarray(x, dtype=np.float64)
            zi = np.zeros((sos_a.shape[0], 2), dtype=np.float64)
            head, zi = signal.sosfilt(sos_a, xd[:switch_at], zi=zi)
            tail, _ = signal.sosfilt(sos_b, xd[switch_at:], zi=zi)
            return np.concatenate([head, tail])
        except Exception:
            raise
        finally:
            pass
