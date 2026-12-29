"""How well one model keeps up on one device."""

from dataclasses import dataclass

from src.hardware.enums import FigureBasis, ModelFit


@dataclass(frozen=True)
class ModelFitResult:
    """The time per hop is None for a guess and for a model that failed."""

    m_model: str
    m_device: str
    m_fit: ModelFit = ModelFit.UNKNOWN
    m_basis: FigureBasis = FigureBasis.NONE
    m_p95_ms: float | None = None

    def m_to_dict(self) -> dict[str, object]:
        """Return the API form."""
        try:
            return {
                "model": self.m_model,
                "device": self.m_device,
                "fit": self.m_fit.value,
                "p95_ms": self.m_p95_ms,
                "basis": self.m_basis.value,
            }
        except Exception:
            return {}
        finally:
            pass
