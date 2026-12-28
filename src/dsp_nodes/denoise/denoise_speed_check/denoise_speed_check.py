"""Times a model on this computer at startup, before audio depends on it."""

import math
import time

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_inference import InferenceConstants
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.win32 import AudioThreadPriority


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
    def s_IsFastEnough(p95_ms: float) -> bool:
        """Compare the slow blocks with the time available.

        Models that pair two hops have no more: their output is due as soon after the second hop.
        """
        try:
            return p95_ms <= DenoiseConstants.SPEED_LIMIT_P95_MS
        except Exception:
            return False
        finally:
            pass

    def m_measure(self, engine: DenoiseEngine) -> float:
        """Return the time that 95% of the blocks stay below, in ms; infinite when it fails.

        A slow result is measured again: the app itself is busy while it starts, and a model
        refused for that reason would be missing for the whole session. The best result counts.
        """
        priority = AudioThreadPriority()
        try:
            priority.m_raise()
            best_ms = float("inf")
            for _ in range(DenoiseConstants.SPEED_CHECK_ATTEMPTS):
                measured_ms = self.__m_measure_once(engine)
                best_ms = min(best_ms, measured_ms)
                is_failing = not math.isfinite(measured_ms)
                if is_failing or DenoiseSpeedCheck.s_IsFastEnough(best_ms):
                    break
            return best_ms
        except Exception:
            return float("inf")
        finally:
            priority.m_restore()

    def __m_measure_once(self, engine: DenoiseEngine) -> float:
        """Time one second of quiet noise; infinite when too many blocks fail."""
        try:
            hop = InferenceConstants.HOP_SAMPLES
            level = float(DspUnitConverter.s_DbToLinear(DenoiseConstants.SPEED_CHECK_LEVEL_DB))
            noise = (
                np.random.default_rng(0).standard_normal((DenoiseConstants.SPEED_CHECK_HOPS, hop))
                * level
            )
            blocks = noise.astype(np.float32)
            out = np.zeros(hop, np.float32)
            times: list[float] = []
            failed = 0
            start = time.perf_counter()
            for index, block in enumerate(blocks):
                began = time.perf_counter()
                failed += 0 if engine.m_process_hop(block, out) else 1
                times.append((time.perf_counter() - began) * DspBaseConstants.MS_PER_SEC)
                due_s = (index + 1) * DenoiseConstants.HOP_MS / DspBaseConstants.MS_PER_SEC
                pause = start + due_s - time.perf_counter()
                if self.__m_is_paced and pause > 0.0:
                    time.sleep(pause)
            if failed > DenoiseConstants.SPEED_CHECK_MAX_FAILED:
                return float("inf")
            return float(np.percentile(times, DenoiseConstants.SPEED_CHECK_PERCENTILE))
        except Exception:
            return float("inf")
        finally:
            pass
