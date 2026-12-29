"""Times a model on this computer at startup, before audio depends on it."""

import math
import time

import numpy as np

from src.dsp_core import DspLog, TimeUnitConstants
from src.dsp_inference import InferenceConstants
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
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
    def s_IsFastEnough(p95_ms: float, budget: DenoiseSpeedBudget) -> bool:
        """Compare the time per hop in the slow blocks with the time there is."""
        try:
            return p95_ms <= budget.m_limit_ms
        except Exception:
            return False
        finally:
            pass

    def m_measure(self, engine: DenoiseEngine, budget: DenoiseSpeedBudget) -> float:
        """Return the time per hop that 95% of the blocks stay below, in ms; infinite on failure.

        A block brings several hops at once, so their times count together (KD-073). That is also
        fair to models that pair two hops and work on every second one only.

        A slow result is measured again: the app itself is busy while it starts, and a model
        refused for that reason would be missing for the whole session. The best result counts.
        """
        priority: AudioThreadPriority | None = None
        try:
            priority = AudioThreadPriority()
            raised = priority.m_raise()
            if raised.m_is_err():
                DspLog.s_Warning(raised.m_get_message(), DenoiseConstants.LOG_COMPONENT)
            best_ms = float("inf")
            for _ in range(DenoiseConstants.SPEED_CHECK_ATTEMPTS):
                measured_ms = self.__m_measure_once(engine, budget.m_hops)
                best_ms = min(best_ms, measured_ms)
                is_failing = not math.isfinite(measured_ms)
                if is_failing or DenoiseSpeedCheck.s_IsFastEnough(best_ms, budget):
                    break
            return best_ms
        except Exception:
            return float("inf")
        finally:
            if priority is not None:
                priority.m_restore()

    def __m_measure_once(self, engine: DenoiseEngine, hops_in_a_row: int) -> float:
        """Time one second of quiet noise; infinite when too many hops fail."""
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
                times.append((time.perf_counter() - began) * TimeUnitConstants.MS_PER_SEC)
                due_s = (index + 1) * DenoiseConstants.HOP_MS / TimeUnitConstants.MS_PER_SEC
                pause = start + due_s - time.perf_counter()
                if self.__m_is_paced and pause > 0.0:
                    time.sleep(pause)
            if failed > DenoiseConstants.SPEED_CHECK_MAX_FAILED:
                return float("inf")
            shares = np.full(hops_in_a_row, 1.0 / hops_in_a_row)
            means = np.convolve(times, shares, mode="valid")
            return float(np.percentile(means, DenoiseConstants.SPEED_CHECK_PERCENTILE))
        except Exception:
            return float("inf")
        finally:
            pass
