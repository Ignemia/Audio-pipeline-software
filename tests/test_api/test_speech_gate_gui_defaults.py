"""The webapp's speech gate defaults, presets and value unions must equal the backend's."""

import re
from pathlib import Path

from src.dsp_core import VoiceActivityState
from src.dsp_nodes.speech_gate import (
    FailPolicy,
    GateOutputMode,
    SpeechGateParameterConfig,
    SpeechGatePresetCatalog,
    SpeechGatePresetId,
    VadBackendId,
)

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"


class TestSpeechGateGuiDefaults:
    """Static comparison of the TypeScript sources with the Python constants."""

    @staticmethod
    def c_Values(body: str) -> dict[str, object]:
        """Read `key: value` pairs of a TypeScript object literal."""
        try:
            values: dict[str, object] = {}
            for key, raw in re.findall(r"(\w+): ('[^']*'|[-\d.]+|true|false)", body):
                if raw.startswith("'"):
                    values[key] = raw.strip("'")
                elif raw in ("true", "false"):
                    values[key] = raw == "true"
                else:
                    values[key] = float(raw)
            return values
        except Exception:
            raise
        finally:
            pass

    def test_gui_unions_list_the_backend_values(self) -> None:
        """Gate mode, fail policy, preset, backend and state unions equal the enums."""
        try:
            types = (SOURCE / "types" / "pipeline.ts").read_text(encoding="utf-8")
            for name, enum in (
                ("SpeechGateMode", GateOutputMode),
                ("SpeechGateFailPolicy", FailPolicy),
                ("SpeechGatePresetId", SpeechGatePresetId),
                ("VadBackendId", VadBackendId),
                ("VoiceActivityState", VoiceActivityState),
            ):
                union = re.search(rf"type {name} = ([^;]+);", types)
                assert union is not None, name
                listed = set(re.findall(r"'(\w+)'", union.group(1)))
                assert listed == {member.value for member in enum}, name
        except Exception:
            raise
        finally:
            pass

    def test_gui_presets_mirror_the_catalog(self) -> None:
        """Every preset of the catalog stands in the page with the same values."""
        try:
            presets = (SOURCE / "constants" / "nodePresets.ts").read_text(encoding="utf-8")
            block = presets[presets.index("  speech_gate: {") :]
            block = block[: block.index("\n  },")]
            found = dict(re.findall(r"(\w+): \{ label: '[^']*', values: \{([^}]*)\}", block))
            assert set(found) == set(SpeechGatePresetCatalog.PRESETS)
            for name, values in SpeechGatePresetCatalog.PRESETS.items():
                assert self.c_Values(found[name]) == {"preset": name, **values}, name
        except Exception:
            raise
        finally:
            pass

    def test_gui_and_backend_defaults_match(self) -> None:
        """A new speech gate card starts with the node's own defaults."""
        try:
            defaults = (SOURCE / "constants" / "pipelineDefaults.ts").read_text(encoding="utf-8")
            block = defaults[defaults.index("    speech_gate: {\n") :]
            block = block[: block.index("\n    },")]
            shown = self.c_Values(block)
            for key, value in SpeechGateParameterConfig.s_Defaults().items():
                assert shown.get(key) == value, key
        except Exception:
            raise
        finally:
            pass
