"""Times of the compressor for the smoothing of its reduction and its upward lift."""

from src.dsp_core import DspBaseConstants
from src.dsp_math import DecoupledGainEnvelope, DspConstants, DspUnitConverter
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants


class CompressorBallisticsSmoother(DecoupledGainEnvelope):
    """Dual-stage charge-form PDR downward smoother paired with 80/10 ms upward safety smoother."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        attack_ms: float = CompressorConstants.DEFAULT_ATTACK_MS,
        release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS,
        auto_release: bool = CompressorConstants.DEFAULT_AUTO_RELEASE,
    ) -> None:
        """Initialize dual-stage PDR downward and upward gain smoothers."""
        try:
            super().__init__()
            if not self.m_configure(
                sample_rate=sample_rate,
                attack_ms=attack_ms,
                release_ms=release_ms,
                auto_release=auto_release,
            ):
                raise RuntimeError("Failed configuring CompressorBallisticsSmoother")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorBallisticsSmoother: {exc}") from exc
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        attack_ms: float,
        release_ms: float,
        auto_release: bool,
    ) -> bool:
        """Compute one-pole attack, fast/slow PDR, charge, and upward safety coefficients."""
        try:
            if sample_rate <= 0:
                return False
            clamped_attack_ms = max(
                CompressorConstants.MIN_ATTACK_MS,
                min(CompressorConstants.MAX_ATTACK_MS, float(attack_ms)),
            )
            clamped_release_ms = max(
                CompressorConstants.MIN_RELEASE_MS,
                min(CompressorConstants.MAX_RELEASE_MS, float(release_ms)),
            )
            # Without auto release both are 0: the slow envelope is then exactly the fast one.
            slow_decay_coeff = DspConstants.ZERO
            slow_charge_coeff = DspConstants.ZERO
            if auto_release:
                charge_ms = max(
                    CompressorConstants.PDR_CHARGE_MIN_MS,
                    CompressorConstants.PDR_CHARGE_RATIO * clamped_release_ms,
                )
                slow_ms = CompressorConstants.PDR_SLOW_RATIO * clamped_release_ms
                slow_decay_coeff = DspUnitConverter.s_TimeMsToCoeff(slow_ms, sample_rate)
                slow_charge_coeff = DspUnitConverter.s_TimeMsToCoeff(charge_ms, sample_rate)
            return self.m_set_coefficients(
                attack=DspUnitConverter.s_TimeMsToCoeff(clamped_attack_ms, sample_rate),
                release=DspUnitConverter.s_TimeMsToCoeff(clamped_release_ms, sample_rate),
                slow_decay=slow_decay_coeff,
                slow_charge=slow_charge_coeff,
                boost_rise=DspUnitConverter.s_TimeMsToCoeff(
                    CompressorConstants.UPWARD_ATTACK_IN_MS, sample_rate
                ),
                boost_fall=DspUnitConverter.s_TimeMsToCoeff(
                    CompressorConstants.UPWARD_RELEASE_OUT_MS, sample_rate
                ),
            )
        except Exception:
            return False
        finally:
            pass
