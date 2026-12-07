"""High-pass filter slope order and preset identifier enumerations."""

from enum import Enum


class HpfSlopeOrder(Enum):
    """Supported slope strings (matching PanelHpf.vue) and their filter orders."""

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
                members = list(cls)
                return members[raw - 1] if 1 <= raw <= len(members) else None
            if not isinstance(raw, str):
                return None
            normalized = " ".join(raw.strip().lower().split())
            for member in cls:
                if member.value.lower() == normalized:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

    def m_get_order_int(self) -> int:
        """Return the filter order 1..4."""
        try:
            return list(type(self)).index(self) + 1
        except Exception:
            return 0
        finally:
            pass


class HpfPresetId(Enum):
    """Built-in high-pass filter preset identifiers."""

    CLOSE = "close"
    FAR = "far"
    HEAVY_DESK = "heavy_desk"

    @classmethod
    def c_TryFromStr(cls, raw: object) -> "HpfPresetId | None":
        """Parse a case-insensitive preset identifier."""
        try:
            if not isinstance(raw, str):
                return None
            normalized = raw.strip().lower()
            for member in cls:
                if member.value == normalized:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass
