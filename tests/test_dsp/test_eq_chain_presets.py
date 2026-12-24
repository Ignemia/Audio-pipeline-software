"""The all-filter presets of the webapp name voice presets that exist (EQ-R12)."""

import re
from pathlib import Path

from src.dsp_nodes.eq import EqPresetCatalog

SOURCE = Path("frontend/webapp/src/constants/overarchingPresets.ts")
NAMED = re.compile(r"eqPreset: '([^']+)',")
CHAIN_PRESET_COUNT = 6


class TestEqChainPresets:
    """Every all-filter preset loads an equalizer curve of the catalog."""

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
