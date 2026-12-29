"""The webapp's equalizer curve codes must equal the backend's CurveType."""

import re
from pathlib import Path

from src.dsp_math import CurveType

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"


class TestEqGuiCurveTypes:
    """Static comparison of eqCurveTypes.ts with the Python enumeration."""

    def test_gui_curve_codes_match_the_backend(self) -> None:
        """Every code is offered once by the page, and the page offers no other."""
        try:
            text = (SOURCE / "constants" / "eqCurveTypes.ts").read_text(encoding="utf-8")
            block = re.search(r"EqCurveTypes = \{(.*?)\} as const", text, re.DOTALL)
            assert block is not None
            codes = dict(re.findall(r"(\w+): '(\w+)'", block.group(1)))
            assert sorted(codes.values()) == sorted(member.value for member in CurveType)
            offered = re.findall(r"value: EqCurveTypes\.(\w+)", text)
            assert sorted(offered) == sorted(codes)
        except Exception:
            raise
        finally:
            pass
