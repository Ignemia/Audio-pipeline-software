"""The webapp's overarching presets must equal the backend's."""

import re
from pathlib import Path

from src.config import OverarchingPresetId

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"


class TestGuiChoiceLists:
    """A value only the page knows would make PUT /api/global refuse the whole change."""

    def test_overarching_preset_lists_match(self) -> None:
        """The presets and the choices of the settings tab equal OverarchingPresetId."""
        try:
            expected = {member.value for member in OverarchingPresetId}
            presets = (SOURCE / "constants" / "overarchingPresets.ts").read_text(encoding="utf-8")
            block = presets[presets.index("export const OVERARCHING_PRESETS") :]
            block = block[: block.index("} satisfies")]
            assert set(re.findall(r"^  (\w+): \{", block, re.MULTILINE)) == expected

            tab = (SOURCE / "components" / "RaSettingsPresets.vue").read_text(encoding="utf-8")
            # The choices of the settings tab are the table itself, so they cannot differ from it.
            assert "OVERARCHING_OPTIONS = Object.entries(OVERARCHING_PRESETS).map(" in tab
        except Exception:
            raise
        finally:
            pass
