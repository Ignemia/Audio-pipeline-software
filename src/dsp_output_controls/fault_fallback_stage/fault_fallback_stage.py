"""The last safety path of a level node: what is heard while the node has a fault."""

import numpy as np

from src.dsp_math import DspConstants, SampleSanitizer, ScratchBuffer
from src.dsp_output_controls.level_stage_constants import LevelStageConstants


class FaultFallbackStage:
    """Sanitizes a block, never makes it louder and holds it within a limit."""

    def __init__(self) -> None:
        """Pre-allocate the output block."""
        try:
            self.__m_out_buf: np.ndarray = np.zeros(
                LevelStageConstants.INITIAL_RAMP_CAPACITY, dtype=np.float32
            )
        except Exception as exc:
            raise RuntimeError("FaultFallbackStage failed") from exc
        finally:
            pass

    def m_apply(self, audio_buffer: np.ndarray, gain: float, limit: float) -> np.ndarray:
        """Return a finite copy times gain, clipped to min(1, limit); silence if not.

        gain is signed: a negative one inverts the polarity. Its amount counts at most as 1.
        """
        try:
            if audio_buffer.ndim != 1:
                return np.zeros_like(audio_buffer)
            block_length = int(audio_buffer.shape[0])
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_length)
            safe = self.__m_out_buf[:block_length]
            SampleSanitizer.s_SanitizeInto(audio_buffer, safe)
            amount_held = max(-DspConstants.UNITY, min(DspConstants.UNITY, gain))
            np.multiply(safe, amount_held, out=safe)
            held = min(LevelStageConstants.SAFETY_LIMIT, limit)
            np.clip(safe, -held, held, out=safe)
            return safe
        except Exception:
            return np.zeros_like(audio_buffer)
        finally:
            pass
