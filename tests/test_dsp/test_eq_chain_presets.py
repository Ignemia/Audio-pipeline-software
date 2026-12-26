"""The all-filter presets and EQ limits of the webapp match the backend (EQ-R12)."""

import re
from pathlib import Path

from src.config import EqPresetLibraryConstants
from src.dsp_nodes.eq import EqConstants, EqPresetCatalog

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "frontend/webapp/src/constants/overarchingPresets.ts"
LIMITS_SOURCE = REPO_ROOT / "frontend/webapp/src/constants/eqLimits.ts"
PRESET_CONSTANTS_SOURCE = REPO_ROOT / "frontend/webapp/src/constants/eqPresetConstants.ts"
NAMED = re.compile(r"eqPreset: '([^']+)',")
CHAIN_PRESET_COUNT = 6


class TestEqChainPresets:
    """Every all-filter preset loads an equalizer curve of the catalog and limits stay in sync."""

    def test_each_names_a_built_in_voice_preset(self) -> None:
        """A renamed or removed voice preset would leave the equalizer unchanged."""
        try:
            named = NAMED.findall(SOURCE.read_text(encoding="utf-8"))
            assert len(named) == CHAIN_PRESET_COUNT
            assert all(EqPresetCatalog.s_Find(preset_id) is not None for preset_id in named), named
        except Exception:
            raise
        finally:
            pass

    def test_frontend_eq_limits_match_backend_constants(self) -> None:
        """Frontend EQ limits and preset title limit stay equal to backend constants."""
        try:
            limits_text = LIMITS_SOURCE.read_text(encoding="utf-8")
            presets_text = PRESET_CONSTANTS_SOURCE.read_text(encoding="utf-8")
            expected_limits = {
                "EQ_MAX_DB": int(EqConstants.MAX_GAIN_DB),
                "EQ_MIN_HZ": int(EqConstants.MIN_FREQUENCY_HZ),
                "EQ_MAX_HZ": int(EqConstants.MAX_FREQUENCY_HZ),
                "MIN_BANDS": EqConstants.MIN_BANDS,
                "MAX_BANDS": EqConstants.MAX_BANDS,
                "DEFAULT_BANDS": EqConstants.DEFAULT_BANDS,
            }
            for name, value in expected_limits.items():
                assert f"export const {name} = {value};" in limits_text, name
            expected_name_max = EqPresetLibraryConstants.MAX_TITLE_CHARS
            assert f"export const PRESET_NAME_MAX = {expected_name_max};" in presets_text
        except Exception:
            raise
        finally:
            pass
