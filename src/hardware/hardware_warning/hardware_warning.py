"""One hint about a part or a model that may be too weak."""

from dataclasses import dataclass, field

from src.dsp_core import NodeIds
from src.hardware.enums import FigureBasis, HardwareWarningId
from src.hardware.hardware_report_keys import HardwareReportKeys


@dataclass(frozen=True)
class HardwareWarning:
    """Without a model it is about the computer; the page has the words for the id."""

    m_id: HardwareWarningId
    m_basis: FigureBasis
    m_numbers: dict[str, float] = field(default_factory=dict)
    m_model: str = ""
    m_device: str = ""

    def m_to_dict(self) -> dict[str, object]:
        """Return the API form."""
        try:
            return {
                HardwareReportKeys.ID: self.m_id.value,
                HardwareReportKeys.NODE_ID: NodeIds.DENOISE if self.m_model else "",
                HardwareReportKeys.MODEL: self.m_model,
                HardwareReportKeys.DEVICE: self.m_device,
                HardwareReportKeys.BASIS: self.m_basis.value,
                HardwareReportKeys.NUMBERS: self.m_numbers,
            }
        except Exception:
            return {}
        finally:
            pass
