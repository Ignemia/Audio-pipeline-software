"""TextEnum, JsonNumber and PresetCatalog: reading values from files and requests."""

from typing import ClassVar

import pytest

from src.common import JsonNumber, PresetCatalog
from src.config import NumericClampHelper
from src.dsp_core import TextEnum


class TestValues:
    """Wrong input gives None, never an error."""

    def test_text_enum_ignores_case_and_outer_spaces(self) -> None:
        """Also for members whose own value has capital letters."""

        class _Mode(TextEnum):
            """Two members."""

            RMS = "RMS"
            FAST = "fast"

        try:
            assert _Mode.s_TryFromStr(" rms ") is _Mode.RMS
            assert _Mode.s_TryFromStr("FAST") is _Mode.FAST
            assert [_Mode.s_TryFromStr(raw) for raw in ("slow", "", None, 1, True)] == [None] * 5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("raw", [True, "3", None, float("nan"), float("inf"), [1]])
    def test_what_is_not_a_number(self, raw: object) -> None:
        """Switches, texts, NaN and infinity are refused."""
        try:
            assert JsonNumber.s_Float(raw) is None and JsonNumber.s_Int(raw) is None
        except Exception:
            raise
        finally:
            pass

    def test_numbers(self) -> None:
        """s_Int wants a whole number; only NumericClampHelper takes text."""
        try:
            assert JsonNumber.s_Float(3) == 3.0 and JsonNumber.s_Float(2.5) == 2.5
            assert JsonNumber.s_Int(3) == 3 and JsonNumber.s_Int(3.0) is None
            assert NumericClampHelper.s_ParseFloat(" 2.5 ") == 2.5
            assert NumericClampHelper.s_ParseInt("2.6") == 3
            assert NumericClampHelper.s_ParseInt(7) == 7
            for raw in (True, "", "nan", "x", None, float("inf")):
                assert NumericClampHelper.s_ParseInt(raw) is None
                assert NumericClampHelper.s_ParseFloat(raw) is None
        except Exception:
            raise
        finally:
            pass

    def test_preset_catalog_returns_copies(self) -> None:
        """Changing a result does not change the preset."""

        class _Presets(PresetCatalog):
            """One preset."""

            PRESETS: ClassVar[dict[str, dict[str, object]]] = {"calm": {"gain": 1.0}}

        try:
            found = _Presets.c_GetPreset(" Calm ")
            assert found == {"gain": 1.0}
            found["gain"] = 9.0
            assert _Presets.c_GetPreset("calm") == {"gain": 1.0}
            assert _Presets.c_GetPreset("loud") is None and _Presets.c_GetPreset(None) is None
            assert tuple(_Presets.PRESETS) == ("calm",) and PresetCatalog.PRESETS == {}
        except Exception:
            raise
        finally:
            pass
