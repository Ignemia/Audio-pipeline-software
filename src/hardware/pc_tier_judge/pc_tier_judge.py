"""Rates the parts of a computer and gives the whole its tier."""

import re

from src.dsp_inference import InferenceConstants, InferenceDeviceInfo
from src.hardware.chip_limit import ChipLimit
from src.hardware.chip_limit_constants import ChipLimitConstants
from src.hardware.enums import HardwareTier, ModelFit, PartRating
from src.hardware.hardware_constants import HardwareConstants


class PcTierJudge:
    """The tiers of docs/plans/m21_hardware_tier_plan.md, section 5.4."""

    @staticmethod
    def c_RateName(name: str, limits: tuple[ChipLimit, ...]) -> PartRating:
        """Return the class of the first product line that fits the name."""
        try:
            plain = " ".join(re.sub(ChipLimitConstants.TRADE_MARKS, "", name, flags=re.I).split())
            ratings = (limit.m_rate(plain) for limit in limits)
            return next((one for one in ratings if one != PartRating.UNKNOWN), PartRating.UNKNOWN)
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass

    @staticmethod
    def s_RateProcessor(name: str, measured_fit: ModelFit) -> PartRating:
        """Rate by the name; measured_fit of DPDFNet-8 counts when the name cannot be read."""
        try:
            rating = PcTierJudge.c_RateName(name, ChipLimitConstants.PROCESSORS)
            if rating != PartRating.UNKNOWN:
                return rating
            by_speed = {
                ModelFit.GOOD: PartRating.HIGH,
                ModelFit.TIGHT: PartRating.MIDDLE,
                ModelFit.TOO_SLOW: PartRating.LOW,
            }
            return by_speed.get(measured_fit, PartRating.UNKNOWN)
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass

    @staticmethod
    def c_RateCard(card: InferenceDeviceInfo) -> PartRating:
        """Rate by name and memory; a name that cannot be read is never above the middle."""
        try:
            if card.m_memory_mb < InferenceConstants.SEPARATE_CARD_MB:  # built-in graphics
                return PartRating.LOW
            if card.m_memory_mb <= HardwareConstants.LOW_CARD_GB * HardwareConstants.MB_PER_GB:
                return PartRating.LOW
            rating = PcTierJudge.c_RateName(card.m_name, ChipLimitConstants.GRAPHICS)
            large_mb = (
                HardwareConstants.HIGH_CARD_GB
                * HardwareConstants.MB_PER_GB
                * HardwareConstants.USABLE_CARD_SHARE
            )
            is_small = rating == PartRating.HIGH and card.m_memory_mb < large_mb
            return PartRating.MIDDLE if is_small or rating == PartRating.UNKNOWN else rating
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass

    @staticmethod
    def s_RateGraphics(cards: tuple[InferenceDeviceInfo, ...] | None) -> PartRating:
        """Return the class of the best card; without any card it is low, None is unknown."""
        try:
            if cards is None:
                return PartRating.UNKNOWN
            ratings = {PcTierJudge.c_RateCard(card) for card in cards}
            best_first = (PartRating.HIGH, PartRating.MIDDLE, PartRating.UNKNOWN)
            return next((one for one in best_first if one in ratings), PartRating.LOW)
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass

    @staticmethod
    def s_RateMemory(memory_mb: int) -> PartRating:
        """8 GB or less is low, 32 GB or more is high; 0 is unknown."""
        try:
            if memory_mb <= 0:
                return PartRating.UNKNOWN
            if memory_mb <= HardwareConstants.LOW_RAM_GB * HardwareConstants.MB_PER_GB:
                return PartRating.LOW
            high_mb = HardwareConstants.HIGH_RAM_GB * HardwareConstants.MB_PER_GB
            is_high = memory_mb >= high_mb * HardwareConstants.USABLE_RAM_SHARE
            return PartRating.HIGH if is_high else PartRating.MIDDLE
        except Exception:
            return PartRating.UNKNOWN
        finally:
            pass

    @staticmethod
    def s_Judge(
        processor: PartRating, graphics: PartRating, memory: PartRating
    ) -> HardwareTier | None:
        """Return BUDGET for three low parts, HIGH for three high ones, else MID.

        None when no part is known.
        """
        try:
            ratings = {processor, graphics, memory}
            if ratings == {PartRating.UNKNOWN}:
                return None
            if ratings == {PartRating.LOW}:
                return HardwareTier.BUDGET
            return HardwareTier.HIGH if ratings == {PartRating.HIGH} else HardwareTier.MID
        except Exception:
            return None
        finally:
            pass
