"""What the app says about this computer."""

from dataclasses import dataclass

from src.hardware.enums import HardwareTier, PartRating, ReportState
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.hardware_report_keys import HardwareReportKeys
from src.hardware.hardware_warning import HardwareWarning
from src.hardware.model_fit_result import ModelFitResult


@dataclass(frozen=True)
class HardwareReport:
    """The parts, their classes, how the models fit, and the warnings, most severe first."""

    m_state: ReportState
    m_facts: HardwareFacts
    m_tier: HardwareTier | None  # None: no part is known
    m_processor_rating: PartRating
    m_graphics_rating: PartRating
    m_memory_rating: PartRating
    m_fits: tuple[ModelFitResult, ...] = ()
    m_warnings: tuple[HardwareWarning, ...] = ()

    def m_to_dict(self) -> dict[str, object]:
        """Return the answer of GET /api/hardware."""
        try:
            processor = self.m_facts.m_processor
            cards = self.m_facts.m_graphics
            return {
                HardwareReportKeys.STATE: self.m_state.value,
                HardwareReportKeys.TIER: self.m_tier.value if self.m_tier else None,
                HardwareReportKeys.PROCESSOR: {
                    HardwareReportKeys.NAME: processor.m_name,
                    HardwareReportKeys.CORES: processor.m_cores,
                    HardwareReportKeys.FAST_CORES: processor.m_fast_cores,
                    HardwareReportKeys.THREADS: processor.m_threads,
                    HardwareReportKeys.RATING: self.m_processor_rating.value,
                },
                HardwareReportKeys.GRAPHICS: None  # nobody could look
                if cards is None
                else [
                    {
                        HardwareReportKeys.KEY: card.m_key,
                        HardwareReportKeys.NAME: card.m_name,
                        HardwareReportKeys.MEMORY_MB: card.m_memory_mb,
                        HardwareReportKeys.USED_BY_GAMES: card.m_is_game_card,
                    }
                    for card in cards
                ],
                HardwareReportKeys.GRAPHICS_RATING: self.m_graphics_rating.value,
                HardwareReportKeys.MEMORY_MB: self.m_facts.m_memory_mb,
                HardwareReportKeys.MEMORY_RATING: self.m_memory_rating.value,
                HardwareReportKeys.FITS: [fit.m_to_dict() for fit in self.m_fits],
                HardwareReportKeys.WARNINGS: [item.m_to_dict() for item in self.m_warnings],
            }
        except Exception as exc:
            raise RuntimeError("The hardware report cannot be written") from exc
        finally:
            pass
