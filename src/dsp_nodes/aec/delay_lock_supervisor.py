"""AEC delay-lock health supervisor distinguishing double-talk from delay shifts.

Grounded in docs/dsp_research/aec_delay_estimation.md (Bershad & Tourneret 2006,
WebRTC AEC3 DelaySelectionThresholds / FilterAnalyzer, and ITU-T G.168 / P.340).
"""

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants
from src.dsp_nodes.aec.constants import AecConstants


class DelayLockSupervisor:
    """Monitors collapsed ERLE and post-lock divergence resets to gate DTD probing and delay unlock.
    """

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self.m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._probe_hops: int = 1
        self._unlock_hops: int = 1
        self._healthy_confirm_hops: int = 1
        self._cooldown_hops: int = 1
        self._poor_erle_blocks: int = 0
        self._healthy_erle_blocks: int = 0
        self._div_anchor: int = 0
        self._cooldown_blocks: int = 0
        self._degraded: bool = False
        self._unlock_count: int = 0
        self.configure(sample_rate=sample_rate)

    @classmethod
    def _ms_to_hops(cls, duration_ms: float, sample_rate: int) -> int:
        """Convert duration in milliseconds to PBFDAF_BLOCK_SIZE hop count cleanly."""
        hops_f = (
            (float(duration_ms) / DspConstants.MS_PER_SEC)
            * float(sample_rate)
            / float(AecConstants.PBFDAF_BLOCK_SIZE)
        )
        return max(1, round(hops_f))

    def configure(self, sample_rate: int) -> bool:
        """Scale millisecond escalation budgets cleanly for sample_rate and reset counters."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        self.m_sample_rate = sr
        self._probe_hops = self._ms_to_hops(AecConstants.DELAY_DTD_PROBE_MS, sr)
        self._unlock_hops = self._ms_to_hops(AecConstants.DELAY_UNLOCK_POOR_ERLE_MS, sr)
        self._healthy_confirm_hops = self._ms_to_hops(AecConstants.DELAY_HEALTHY_CONFIRM_MS, sr)
        self._cooldown_hops = self._ms_to_hops(AecConstants.DELAY_UNLOCK_COOLDOWN_MS, sr)
        self.reset()
        return True

    def reset(self) -> bool:
        """Clear escalation counters, cooldown timer, degraded flag, and divergence anchor."""
        self._poor_erle_blocks = 0
        self._healthy_erle_blocks = 0
        self._div_anchor = 0
        self._cooldown_blocks = 0
        self._degraded = False
        self._unlock_count = 0
        return True

    def on_lock_acquired(self, divergence_resets: int) -> bool:
        """Clear degraded state and re-anchor divergence counter when delay alignment locks."""
        self._poor_erle_blocks = 0
        self._healthy_erle_blocks = 0
        self._div_anchor = max(0, divergence_resets)
        self._degraded = False
        return True

    def on_in_tail_confirmed(self, divergence_resets: int) -> bool:
        """Confirm aligned echo peak sits in front causal tail, clearing false unlock risk during
        speech.
        """
        self._poor_erle_blocks = 0
        self._div_anchor = max(0, divergence_resets)
        self._degraded = False
        return True

    def observe(
        self,
        is_locked: bool,
        has_ref: bool,
        ref_energy: float,
        erle_db: float,
        divergence_resets: int,
    ) -> tuple[bool, bool]:
        """Return (allow_dtd_probe, trigger_unlock) from current lock, reference, ERLE, and reset
        telemetry.
        """
        if self._cooldown_blocks > 0:
            self._cooldown_blocks -= 1

        if not is_locked:
            self._degraded = True
            return (True, False)

        if not has_ref or ref_energy < AecConstants.CORR_MIN_REF_ENERGY:
            return (self._degraded, False)

        div_count = max(0, divergence_resets)
        delta_div = max(0, div_count - self._div_anchor)
        if erle_db < AecConstants.DELAY_UNLOCK_LOW_ERLE_DB:
            self._poor_erle_blocks += 1
            self._healthy_erle_blocks = 0
        elif erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB:
            self._healthy_erle_blocks += 1
            self._poor_erle_blocks = max(
                0, self._poor_erle_blocks - AecConstants.DELAY_HEALTHY_DECAY_STEP
            )
            if self._healthy_erle_blocks >= self._healthy_confirm_hops:
                self._div_anchor = div_count
                delta_div = 0
                self._degraded = False

        allow_dtd_probe = self._poor_erle_blocks >= self._probe_hops or (
            delta_div >= AecConstants.DELAY_PROBE_DIV_RESETS
            and erle_db < AecConstants.DELAY_RESET_BYPASS_ERLE_DB
        )
        if allow_dtd_probe:
            self._degraded = True

        trigger_unlock = self._cooldown_blocks == 0 and (
            self._poor_erle_blocks >= self._unlock_hops
            or (
                delta_div >= AecConstants.DELAY_UNLOCK_DIV_RESETS
                and erle_db < AecConstants.DELAY_RESET_BYPASS_ERLE_DB
            )
        )
        if trigger_unlock:
            self._unlock_count += 1
            self._poor_erle_blocks = 0
            self._healthy_erle_blocks = 0
            self._div_anchor = div_count
            self._cooldown_blocks = self._cooldown_hops
            self._degraded = True

        return (allow_dtd_probe, trigger_unlock)

    def is_degraded(self) -> bool:
        """Return True while supervisor suspects stale alignment until confirmed healthy or re-
        locked.
        """
        return self._degraded

    def get_unlock_count(self) -> int:
        """Return cumulative Tier-2 delay unlock transitions performed since reset."""
        return self._unlock_count
