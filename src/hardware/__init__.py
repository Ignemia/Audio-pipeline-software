"""What this computer is made of, how fast it is and what may be too heavy for it."""

from src.hardware.chip_limit import ChipLimit
from src.hardware.chip_limit_constants import ChipLimitConstants
from src.hardware.enums import (
    FigureBasis,
    HardwareTier,
    HardwareWarningId,
    ModelFit,
    PartRating,
    ReportState,
)
from src.hardware.hardware_constants import HardwareConstants
from src.hardware.hardware_fact_reader import HardwareFactReader
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.hardware_package_info import HardwarePackageInfo
from src.hardware.hardware_report import HardwareReport
from src.hardware.hardware_report_builder import HardwareReportBuilder
from src.hardware.hardware_report_keys import HardwareReportKeys
from src.hardware.hardware_report_service import HardwareReportService
from src.hardware.hardware_warning import HardwareWarning
from src.hardware.model_fit_judge import ModelFitJudge
from src.hardware.model_fit_result import ModelFitResult
from src.hardware.pc_tier_judge import PcTierJudge
from src.hardware.processor_facts import ProcessorFacts

__all__ = [
    "ChipLimit",
    "ChipLimitConstants",
    "FigureBasis",
    "HardwareConstants",
    "HardwareFactReader",
    "HardwareFacts",
    "HardwarePackageInfo",
    "HardwareReport",
    "HardwareReportBuilder",
    "HardwareReportKeys",
    "HardwareReportService",
    "HardwareTier",
    "HardwareWarning",
    "HardwareWarningId",
    "ModelFit",
    "ModelFitJudge",
    "ModelFitResult",
    "PartRating",
    "PcTierJudge",
    "ProcessorFacts",
    "ReportState",
]
