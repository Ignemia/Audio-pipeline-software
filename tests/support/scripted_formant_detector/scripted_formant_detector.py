"""FormantDetector whose activation follows a script, on the real 20 ms hop grid."""

import numpy as np

from src.dsp_math import MonoHopFramer, StreamingResampler
from src.dsp_nodes.formant_vad import FormantDecision, FormantDetector


class ScriptedFormantDetector(FormantDetector):
    """Counts hops exactly like the real detector but plays given probabilities."""

    def __init__(
        self, probabilities: np.ndarray, fail_at_hop: int = -1, kinds: np.ndarray | None = None
    ) -> None:
        """Store the script; kinds names the VoiceKind that is heard in every hop."""
        try:
            self.m_kinds: np.ndarray | None = kinds
            self.m_script: np.ndarray = probabilities
            self.m_fail_at_hop: int = fail_at_hop
            self.m_index: int = 0
            self.m_resampler: StreamingResampler = StreamingResampler()
            self.m_framer: MonoHopFramer = MonoHopFramer(320)
            self.m_hop: np.ndarray = np.zeros(320, dtype=np.float32)
            self.m_decisions: list[FormantDecision] = []
            super().__init__()
        except Exception:
            raise
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the resampler."""
        try:
            return self.m_resampler.m_configure(sample_rate, 16000).m_is_ok() and self.m_reset()
        except Exception:
            raise
        finally:
            pass

    def m_is_ready(self) -> bool:
        """The script is always loaded."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_run(self, audio: np.ndarray, count: int) -> int:
        """Emit one scripted decision per finished hop."""
        try:
            self.m_decisions = []
            resampled = self.m_resampler.m_process(audio[:count])
            position = 0
            while position < resampled.shape[0]:
                rest = resampled.shape[0] - position
                position += self.m_framer.m_push(resampled[position:], rest)
                while self.m_framer.m_has_hop():
                    self.m_framer.m_pop_hop(self.m_hop)
                    if self.m_index == self.m_fail_at_hop:
                        raise RuntimeError("scripted detector failure")
                    decision = FormantDecision()
                    last = self.m_script.shape[0] - 1
                    value = float(self.m_script[min(self.m_index, last)])
                    decision.m_open_probability = value
                    if self.m_kinds is not None:
                        heard = int(self.m_kinds[min(self.m_index, last)])
                        decision.m_kind_probabilities[:] = np.arange(1, 4) == heard
                    self.m_decisions.append(decision)
                    self.m_index += 1
            return len(self.m_decisions)
        except Exception:
            raise
        finally:
            pass

    def m_get_decision(self, hop_index: int) -> FormantDecision:
        """Return a scripted decision."""
        try:
            return self.m_decisions[hop_index]
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Restart the script."""
        try:
            self.m_index = 0
            self.m_resampler.m_reset()
            return self.m_framer.m_reset()
        except Exception:
            raise
        finally:
            pass
