"""How fast a model must be for the blocks of the audio device."""

import math
from dataclasses import dataclass

from src.dsp_inference import InferenceConstants
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


@dataclass(frozen=True)
class DenoiseSpeedBudget:
    """The hops that one block brings at once, and the time that each of them may take."""

    m_hops: int = 1
    m_limit_ms: float = DenoiseConstants.SPEED_LIMIT_P95_MS

    @staticmethod
    def s_ForBlock(block: int, sample_rate: int, stability_ms: float) -> "DenoiseSpeedBudget":
        """Return the budget of one block of the device; block 0 (not known yet): of one hop.

        All hops of a block are due when the next block plays, plus the stability buffer. No hop
        gets more than its own length, or the model falls behind for good.
        """
        try:
            block_ms = DspUnitConverter.s_SamplesToMs(block, sample_rate)
            if block_ms <= DenoiseConstants.HOP_MS:
                return DenoiseSpeedBudget()
            host_hop = InferenceConstants.HOP_SAMPLES * sample_rate / InferenceConstants.SAMPLE_RATE
            hops = min(math.ceil(block / host_hop), DenoiseConstants.SPEED_CHECK_HOPS)
            limit_ms = min(DenoiseConstants.SPEED_LIMIT_P95_MS, (block_ms + stability_ms) / hops)
            return DenoiseSpeedBudget(hops, limit_ms)
        except Exception as exc:
            raise RuntimeError(f"Denoise speed budget failed: {exc}") from exc
        finally:
            pass
