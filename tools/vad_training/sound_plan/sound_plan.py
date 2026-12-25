"""What holds for one sound in every round of a program."""

from dataclasses import asdict, dataclass
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.specialist_rule import SpecialistRule


@dataclass(frozen=True)
class SoundPlan:
    """How far the network looks back, when it must tell voices apart, and what counts for it."""

    m_lookback: float = 0.0  # ms, 0 = off
    m_apart: float = 200.0  # ms after a voice began; before that a mix-up costs nothing
    m_own: float = SpecialistRule.OWN
    m_others: float = SpecialistRule.OTHERS

    OWN_LIMITS = (0.1, 0.9)

    def __post_init__(self) -> bool:
        """Refuse values that cannot be trained with."""
        try:
            most, (least, highest) = N.LOOKBACK_MOST_MS, self.OWN_LIMITS
            if self.m_lookback and not N.HOP_MS <= self.m_lookback <= most:
                raise ValueError(f"Looks back: must be 0, or from {N.HOP_MS:g} to {most:g} ms")
            if not 0.0 <= self.m_apart <= most:
                raise ValueError(f"Tells voices apart after: must be from 0 to {most:g} ms")
            if not least <= self.m_own <= highest:
                raise ValueError(
                    f"Recognising the own sound: must be from {least:.0%} to {highest:.0%}"
                )
            if not 0.0 <= self.m_others <= 1.0 - self.m_own + 1e-9:
                raise ValueError("Own sound and other voices: together at most 100 %")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_times(self) -> tuple[float, ...]:
        """Return the lookback times as the network needs them."""
        try:
            return (self.m_lookback,) if self.m_lookback else ()
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Return the values for a file."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "SoundPlan":
        """Return the plan of a file; raises ValueError for values it cannot have."""
        try:
            return SoundPlan(**{f"m_{name}": float(value) for name, value in raw.items()})
        except (TypeError, AttributeError) as exc:
            raise ValueError(f"not a plan for a sound: {exc}") from exc
        finally:
            pass
