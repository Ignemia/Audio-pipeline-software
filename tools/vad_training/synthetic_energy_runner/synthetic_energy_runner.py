"""Energy teacher for the synthetic corpus, whose tones no real speech detector accepts."""

import numpy as np

from src.dsp_math import LevelMeter
from src.dsp_nodes.speech_gate import IVadHopScorer, VadOutputColumn
from tools.vad_training.vad_training_constants import VadTrainingConstants


class SyntheticEnergyRunner(IVadHopScorer):
    """Hop scorer: p = 1 when a 20 ms hop of the clean clip is loud.

    Valid only because the synthetic voice clips are silent between syllables. Never use it to
    label real recordings.
    """

    RMS_THRESHOLD: float = 0.02

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms at 16 kHz)."""
        try:
            return VadTrainingConstants.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write 1.0 for a loud hop, else 0.0; no singing head."""
        try:
            out[VadOutputColumn.SPEECH] = 1.0 if LevelMeter.s_Rms(hop) > self.RMS_THRESHOLD else 0.0
            out[VadOutputColumn.SINGING] = np.nan
            return True
        except Exception:
            out[VadOutputColumn.SPEECH] = 0.0
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Stateless."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass
