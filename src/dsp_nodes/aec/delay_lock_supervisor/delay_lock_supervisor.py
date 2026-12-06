"""AEC delay-lock health supervisor distinguishing double-talk from delay shifts."""

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants
from src.dsp_nodes.aec.aec_constants import AecConstants


class DelayLockSupervisor:
    """Monitors collapsed ERLE and divergence resets to gate DTD probing and delay unlock."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize delay-lock escalation counters and millisecond hop budgets."""
        try:
            self.m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_probe_hops: int = 1
            self.__m_unlock_hops: int = 1
            self.__m_healthy_confirm_hops: int = 1
            self.__m_cooldown_hops: int = 1
            self.__m_poor_erle_blocks: int = 0
            self.__m_healthy_erle_blocks: int = 0
            self.__m_div_anchor: int = 0
            self.__m_cooldown_blocks: int = 0
            self.__m_degraded: bool = False
            self.__m_unlock_count: int = 0
            if not self.m_configure(sample_rate=sample_rate):
                raise RuntimeError("Failed configuring DelayLockSupervisor")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DelayLockSupervisor: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_MsToHops(duration_ms: float, sample_rate: int) -> int:
        """Convert duration in milliseconds to PBFDAF_BLOCK_SIZE hop count cleanly."""
        try:
            hops_f = (
                (float(duration_ms) / DspConstants.MS_PER_SEC)
                * float(sample_rate)
                / float(AecConstants.PBFDAF_BLOCK_SIZE)
            )
            return max(1, round(hops_f))
        except Exception:
            return 1
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Scale millisecond escalation budgets cleanly for sample_rate and reset counters."""
        try:
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.m_sample_rate = sr
            self.__m_probe_hops = DelayLockSupervisor.c_MsToHops(
                AecConstants.DELAY_DTD_PROBE_MS, sr
            )
            self.__m_unlock_hops = DelayLockSupervisor.c_MsToHops(
                AecConstants.DELAY_UNLOCK_POOR_ERLE_MS, sr
            )
            self.__m_healthy_confirm_hops = DelayLockSupervisor.c_MsToHops(
                AecConstants.DELAY_HEALTHY_CONFIRM_MS, sr
            )
            self.__m_cooldown_hops = DelayLockSupervisor.c_MsToHops(
                AecConstants.DELAY_UNLOCK_COOLDOWN_MS, sr
            )
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear escalation counters, cooldown timer, degraded flag, and divergence anchor."""
        try:
            self.__m_poor_erle_blocks = 0
            self.__m_healthy_erle_blocks = 0
            self.__m_div_anchor = 0
            self.__m_cooldown_blocks = 0
            self.__m_degraded = False
            self.__m_unlock_count = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_on_lock_acquired(self, divergence_resets: int) -> bool:
        """Clear degraded state and re-anchor divergence counter when delay alignment locks."""
        try:
            self.__m_poor_erle_blocks = 0
            self.__m_healthy_erle_blocks = 0
            self.__m_div_anchor = max(0, divergence_resets)
            self.__m_degraded = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_on_in_tail_confirmed(self, divergence_resets: int) -> bool:
        """Confirm aligned echo peak sits in front causal tail cleanly."""
        try:
            self.__m_poor_erle_blocks = 0
            self.__m_div_anchor = max(0, divergence_resets)
            self.__m_degraded = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_observe(
        self,
        is_locked: bool,
        has_ref: bool,
        ref_energy: float,
        erle_db: float,
        divergence_resets: int,
    ) -> tuple[bool, bool]:
        """Return (allow_dtd_probe, trigger_unlock) from lock, reference, ERLE, and reset state."""
        try:
            if self.__m_cooldown_blocks > 0:
                self.__m_cooldown_blocks -= 1
            if not is_locked:
                self.__m_degraded = True
                return (True, False)
            if not has_ref or ref_energy < AecConstants.CORR_MIN_REF_ENERGY:
                return (self.__m_degraded, False)

            div_count = max(0, divergence_resets)
            delta_div = max(0, div_count - self.__m_div_anchor)
            if erle_db < AecConstants.DELAY_UNLOCK_LOW_ERLE_DB:
                self.__m_poor_erle_blocks += 1
                self.__m_healthy_erle_blocks = 0
            elif erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB:
                self.__m_healthy_erle_blocks += 1
                self.__m_poor_erle_blocks = max(
                    0, self.__m_poor_erle_blocks - AecConstants.DELAY_HEALTHY_DECAY_STEP
                )
                if self.__m_healthy_erle_blocks >= self.__m_healthy_confirm_hops:
                    self.__m_div_anchor = div_count
                    delta_div = 0
                    self.__m_degraded = False

            allow_dtd_probe = self.__m_poor_erle_blocks >= self.__m_probe_hops or (
                delta_div >= AecConstants.DELAY_PROBE_DIV_RESETS
                and erle_db < AecConstants.DELAY_RESET_BYPASS_ERLE_DB
            )
            if allow_dtd_probe:
                self.__m_degraded = True

            trigger_unlock = self.__m_cooldown_blocks == 0 and (
                self.__m_poor_erle_blocks >= self.__m_unlock_hops
                or (
                    delta_div >= AecConstants.DELAY_UNLOCK_DIV_RESETS
                    and erle_db < AecConstants.DELAY_RESET_BYPASS_ERLE_DB
                )
            )
            if trigger_unlock:
                self.__m_unlock_count += 1
                self.__m_poor_erle_blocks = 0
                self.__m_healthy_erle_blocks = 0
                self.__m_div_anchor = div_count
                self.__m_cooldown_blocks = self.__m_cooldown_hops
                self.__m_degraded = True
            return (allow_dtd_probe, trigger_unlock)
        except Exception:
            return (self.__m_degraded, False)
        finally:
            pass

    def m_is_degraded(self) -> bool:
        """Return True while supervisor suspects stale alignment pending re-confirmation."""
        try:
            return self.__m_degraded
        except Exception:
            return False
        finally:
            pass

    def m_get_unlock_count(self) -> int:
        """Return cumulative Tier-2 delay unlock transitions performed since reset."""
        try:
            return self.__m_unlock_count
        except Exception:
            return 0
        finally:
            pass

