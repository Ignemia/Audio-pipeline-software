"""The curve table of docs/plans/m14_002_voice_presets_plan.md, copied cell by cell."""

from typing import ClassVar


class EqPresetPlanTable:
    """Expected gains per preset reference; "cut" removes a band (-18 dB)."""

    CUT_DB: float = -18.0
    FREQUENCIES: tuple[float, ...] = (
        25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000,
    )  # fmt: skip
    ROWS: ClassVar[dict[str, str]] = {
        "flat": "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0",
        "radio:general": (
            "cut -12 -4 +2 +2.5 -1 -2.5 -1.5 0 +0.5 +1.5 +2.5 +1.5 +1 0"
        ),
        "radio:low": (
            "cut -12 -3 +1.5 +0.5 -2.5 -3 -1.5 0 +1 +2.5 +3 +2 +1 0"
        ),
        "radio:high": (
            "cut cut -12 -5 +1 +2.5 -1 -2 -1 0 +1 +1.5 0 +0.5 0"
        ),
        "asmr:general": (
            "cut -12 -6 -2.5 0 0 -1.5 -1 0 +0.5 +1 +1.5 +1 +1 +1"
        ),
        "asmr:low": (
            "cut -12 -6 -3 -1.5 -1.5 -2 -1 0 +1 +1.5 +2 +1.5 +1 +1"
        ),
        "asmr:high": (
            "cut cut -10 -4 +1 +1.5 0 -1 0 +0.5 +1 +1 -1 +1 +1"
        ),
        "clarity:general": (
            "cut -12 -6 -2 -1 -2 -2.5 -1 +0.5 +1.5 +2.5 +3 +1 +0.5 0"
        ),
        "clarity:low": (
            "cut -12 -5 -2 -2.5 -3.5 -3 -1 +0.5 +2 +3 +3 +1.5 +0.5 0"
        ),
        "clarity:high": (
            "cut cut -12 -6 -1 -1 -2.5 -2 0 +1 +2 +1.5 -1 +0.5 0"
        ),
        "extreme:low": (
            "cut -12 -6 -4 -3.5 -3 -2 -0.5 +0.5 +1.5 +2.5 +3 +2 +1 0"
        ),
        "extreme:high": (
            "cut cut cut -8 +1 +3 +2 0 -0.5 -1.5 -2.5 -3 -3 -1.5 -0.5"
        ),
        "walkie": (
            "cut cut cut cut cut -6 0 +1 +3 +4 +3 cut cut cut cut"
        ),
        "boost": (
            "cut -12 -3 +2 +3 +2 +2 +2 +3 +3.5 +4 +4 +3 +2 +1"
        ),
        "dynamic": (
            "cut -12 -2 +2.5 +3 0 -3 -2 0 +1.5 +3 +4 +2.5 +1 -1"
        ),
        "balanced": (
            "cut -12 -5 -1 0 -1 -1.5 -0.5 0 +0.5 +1 +1 +0.5 +0.5 0"
        ),
        "less_nasal": (
            "cut -12 -5 0 +1 +0.5 0 -2 -4 -3.5 -1 +0.5 +0.5 0 0"
        ),
    }

    @classmethod
    def c_Gains(cls, reference: str) -> list[float]:
        """Return the fifteen gains of one row."""
        try:
            cells = cls.ROWS[reference].split()
            return [cls.CUT_DB if cell == "cut" else float(cell) for cell in cells]
        except Exception:
            raise
        finally:
            pass
