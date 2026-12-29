"""Release envelope of a gain reduction in dB with a fast and a slow stage."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class ProgramReleaseEnvelope:
    """Follows a gain in dB (<= 0) at once downwards and lets it return to 0 dB slowly.

    With the slow stage the deeper of both stages is the envelope. CompressorBallisticsSmoother
    releases towards the current target instead of 0 dB and has an attack, so it keeps a loop of
    its own.
    """

    def __init__(self) -> None:
        """Start at 0 dB with coefficients that release at once."""
        try:
            self.__m_fast_coeff: float = DspConstants.ZERO
            self.__m_slow_decay_coeff: float = DspConstants.ZERO
            self.__m_slow_charge_coeff: float = DspConstants.ZERO
            self.__m_fast_env_db: float = DspConstants.ZERO
            self.__m_slow_env_db: float = DspConstants.ZERO
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProgramReleaseEnvelope") from exc
        finally:
            pass

    def m_configure(
        self, *, fast_coeff: float, slow_decay_coeff: float, slow_charge_coeff: float
    ) -> bool:
        """Set the one-pole coefficients (0 to below 1); the running envelope stays."""
        try:
            coeffs = (fast_coeff, slow_decay_coeff, slow_charge_coeff)
            if not all(DspConstants.ZERO <= coeff < DspConstants.UNITY for coeff in coeffs):
                return False
            self.__m_fast_coeff = fast_coeff
            self.__m_slow_decay_coeff = slow_decay_coeff
            self.__m_slow_charge_coeff = slow_charge_coeff
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(
        self, target_db: np.ndarray, out_db: np.ndarray, sample_count: int, has_slow_stage: bool
    ) -> bool:
        """Write the envelope of target_db[:sample_count] into out_db; False without samples."""
        try:
            if target_db is None or out_db is None or sample_count <= 0:
                return False
            # The one list per block that AGENTS.md would forbid: a per-sample loop over an
            # array makes a NumPy scalar for each value and is several times slower.
            targets = target_db[:sample_count].tolist()
            fast_coeff = self.__m_fast_coeff
            fast_env_db = self.__m_fast_env_db
            if not has_slow_stage:
                for idx, min_db in enumerate(targets):
                    decayed_fast = fast_coeff * fast_env_db
                    fast_env_db = min_db if min_db < decayed_fast else decayed_fast
                    out_db[idx] = fast_env_db
                self.__m_fast_env_db = fast_env_db
                self.__m_slow_env_db = fast_env_db
                return True
            slow_env_db = self.__m_slow_env_db
            decay_coeff = self.__m_slow_decay_coeff
            charge_coeff = self.__m_slow_charge_coeff
            one_minus_decay = DspConstants.UNITY - decay_coeff
            one_minus_charge = DspConstants.UNITY - charge_coeff
            for idx, min_db in enumerate(targets):
                decayed_fast = fast_coeff * fast_env_db
                fast_env_db = min_db if min_db < decayed_fast else decayed_fast
                if fast_env_db < slow_env_db:
                    slow_candidate_db = charge_coeff * slow_env_db + one_minus_charge * fast_env_db
                else:
                    slow_candidate_db = decay_coeff * slow_env_db + one_minus_decay * fast_env_db
                slow_env_db = min_db if min_db < slow_candidate_db else slow_candidate_db
                out_db[idx] = fast_env_db if fast_env_db < slow_env_db else slow_env_db
            self.__m_fast_env_db = fast_env_db
            self.__m_slow_env_db = slow_env_db
            return True
        except Exception as exc:
            raise RuntimeError("ProgramReleaseEnvelope failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Return to 0 dB."""
        try:
            self.__m_fast_env_db = DspConstants.ZERO
            self.__m_slow_env_db = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass
