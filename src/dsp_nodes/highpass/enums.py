"""High-pass filter slope order and preset identifier enumerations."""

from src.dsp_core import TextEnum
from src.dsp_math import DspConstants


class HpfSlopeOrder(TextEnum):
    """Supported slope strings (matching RaPanelHpf.vue) and their filter orders."""

    ORDER_1 = "6 dB/oct"
    ORDER_2 = "12 dB/oct"
    ORDER_3 = "18 dB/oct"
    ORDER_4 = "24 dB/oct"

    @classmethod
    def c_TryFromInput(cls, raw: object) -> "HpfSlopeOrder | None":
        """Parse a UI slope string (case-insensitive) or an int order 1..4; reject bool."""
        try:
            if isinstance(raw, bool):
                return None
            if isinstance(raw, int):
                return next((slope for slope in cls if slope.m_get_order_int() == raw), None)
            if not isinstance(raw, str):
                return None
            return cls.s_TryFromStr(" ".join(raw.split()))
        except Exception:
            return None
        finally:
            pass

    def m_get_order_int(self) -> int:
        """Return the filter order 1..4, read from the dB per octave the member is named by."""
        try:
            db_per_octave = int(self.value.split(" ", 1)[0])
            return db_per_octave // DspConstants.DB_PER_OCTAVE_PER_ORDER
        except Exception as exc:
            raise RuntimeError(f"HpfSlopeOrder without a slope in its text: {self.value}") from exc
        finally:
            pass


class HpfPresetId(TextEnum):
    """Built-in high-pass filter preset identifiers."""

    CLOSE = "close"
    FAR = "far"
    HEAVY_DESK = "heavy_desk"
