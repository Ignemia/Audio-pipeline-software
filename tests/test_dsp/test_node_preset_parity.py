"""The gate and echo canceller presets of the web app are the ones of the backend catalogs."""

import re
from pathlib import Path

from src.common import PresetCatalog
from src.dsp_nodes.aec import AecPresetCatalog, AecPresetId
from src.dsp_nodes.gate import GatePresetCatalog, GatePresetId


class TestNodePresetParity:
    """Compares nodePresets.ts with the Python preset catalogs."""

    PRESETS_TS: Path = (
        Path(__file__).resolve().parents[2]
        / "frontend"
        / "webapp"
        / "src"
        / "constants"
        / "nodePresets.ts"
    )
    NODE_PATTERN: str = r"\n  {node}: \{{(.*?)\n  \}}"
    PRESET_PATTERN: str = r"(\w+): \{\s*label: '[^']*',\s*values: \{(.*?)\}"
    VALUE_PATTERN: str = r"(\w+): ('[^']*'|true|false|-?[\d.]+)"

    def m_read_web_presets(self, node: str) -> dict[str, dict[str, object]]:
        """Return preset id to values as the page spells them for one node."""
        try:
            text = self.PRESETS_TS.read_text(encoding="utf-8")
            block = re.search(self.NODE_PATTERN.format(node=node), text, re.DOTALL)
            assert block is not None, node
            words = {"true": True, "false": False}
            return {
                name: {
                    key: words[raw]
                    if raw in words
                    else raw.strip("'")
                    if raw.startswith("'")
                    else float(raw)
                    for key, raw in re.findall(self.VALUE_PATTERN, body)
                }
                for name, body in re.findall(self.PRESET_PATTERN, block.group(1), re.DOTALL)
            }
        except Exception:
            raise
        finally:
            pass

    def test_gate_and_aec_presets_equal_backend_catalogs(self) -> None:
        """Same preset ids in the same order, and the same values under each."""
        try:
            checked: tuple[tuple[str, type[PresetCatalog], type], ...] = (
                ("gate", GatePresetCatalog, GatePresetId),
                ("aec", AecPresetCatalog, AecPresetId),
            )
            for node, catalog, ids in checked:
                webapp = self.m_read_web_presets(node)
                assert list(webapp) == [member.value for member in ids], node
                assert list(webapp) == list(catalog.PRESETS), node
                assert webapp == catalog.PRESETS, node
        except Exception:
            raise
        finally:
            pass
