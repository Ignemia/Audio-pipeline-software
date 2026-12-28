"""Energy teacher for the synthetic corpus, whose tones no real speech detector accepts."""

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class SyntheticEnergyRunner:
    """Duck-typed VadModelRunner: p = 1 when a 20 ms hop of the clean clip is loud.

    Valid only because the synthetic voice clips are silent between syllables. Never use it to
    label real recordings.
    """

    RMS_THRESHOLD: float = 0.02

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms at 16 kHz)."""
        try:
            return K.HOP_SAMPLES
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Write 1.0 for a loud hop, else 0.0; no singing head."""
        try:
            out[0] = 1.0 if float(np.sqrt(np.mean(np.square(hop)))) > self.RMS_THRESHOLD else 0.0
            out[1] = np.nan
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            out[0] = 0.0
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Stateless."""
        try:
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
