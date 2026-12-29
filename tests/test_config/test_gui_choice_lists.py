"""The webapp's overarching presets and hardware tiers must equal the backend's."""

import re
from pathlib import Path

from src.config import HardwareTier, OverarchingPresetId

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

    def test_hardware_tier_lists_match(self) -> None:
        """The tier type and the buttons of the test bar equal HardwareTier."""
        try:
            expected = [member.value for member in HardwareTier]
            types = (SOURCE / "types" / "pipeline.ts").read_text(encoding="utf-8")
            listed = re.search(r"HARDWARE_TIERS = \[(.*?)\]", types)
            assert listed is not None
            assert re.findall(r"'(\w+)'", listed.group(1)) == expected

            bar = (SOURCE / "components" / "RaTestEnvironmentBar.vue").read_text(encoding="utf-8")
            assert re.findall(r"tier: '(\w+)'", bar) == expected
        except Exception:
            raise
        finally:
            pass
