"""Times a model on this computer at startup, before audio depends on it."""

import time

import numpy as np

from src.dsp_inference import AudioThreadPriority, InferenceConstants
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class DenoiseSpeedCheck:
    """One second of quiet noise at the pace of real audio, so power saving counts too."""

    def __init__(self, is_paced: bool = True) -> None:
        """is_paced False runs without pauses (tests)."""
        try:
            self.__m_is_paced: bool = is_paced
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseSpeedCheck") from exc
        finally:
            pass

    @staticmethod
    def s_IsFastEnough(p95_ms: float, is_last: bool, period_ms: float = C.HOP_MS) -> bool:
        """Compare the slow blocks with the time available.

        is_last allows more: nothing lighter is left, or the user chose this by hand.
        period_ms is longer for models that work on several blocks at once.
        """
        try:
            limit = C.SPEED_LIMIT_LAST_P95_MS if is_last else C.SPEED_LIMIT_P95_MS
            return p95_ms <= limit * period_ms / C.HOP_MS
        except Exception:
            return False
        finally:
            pass

    def m_measure(self, engine: DenoiseEngine) -> float:
        """Return the time that 95% of the blocks stay below, in ms; infinite when it fails."""
        priority = AudioThreadPriority()
        try:
            priority.m_raise()
            hop = InferenceConstants.HOP_SAMPLES
            level = float(DspUnitConverter.s_DbToLinear(C.SPEED_CHECK_LEVEL_DB))
            noise = np.random.default_rng(0).standard_normal((C.SPEED_CHECK_HOPS, hop)) * level
            blocks = noise.astype(np.float32)
            out = np.zeros(hop, np.float32)
            times: list[float] = []
            failed = 0
            start = time.perf_counter()
            for index, block in enumerate(blocks):
                began = time.perf_counter()
                failed += 0 if engine.m_process_hop(block, out) else 1
                times.append((time.perf_counter() - began) * 1000.0)
                pause = start + (index + 1) * C.HOP_MS / 1000.0 - time.perf_counter()
                if self.__m_is_paced and pause > 0.0:
                    time.sleep(pause)
            if failed > C.SPEED_CHECK_MAX_FAILED:
                return float("inf")
            return float(np.percentile(times, C.SPEED_CHECK_PERCENTILE))
        except Exception:
            return float("inf")
        finally:
            priority.m_restore()
