"""Unit tests for NodeSettingsLoader error handling and bypass parsing."""

import json
from pathlib import Path

from src.dsp_cli import NodeSettingsLoader
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.denoise import DenoiseNode
from src.dsp_nodes.speech_gate import SpeechGateNode, SpeechGateParamKeys


class TestSettingsLoaderErrors:
    """Settings file failure modes."""

    def test_unreadable_non_object_missing_node_and_bad_mode(self, tmp_path: Path) -> None:
        """Verify malformed JSON, non-dict JSON, missing node, and bad mode are rejected."""
        try:
            garbage = tmp_path / "g.json"
            garbage.write_text("{not json")
            assert NodeSettingsLoader.s_Load(garbage, "gate").m_is_err()
            listy = tmp_path / "l.json"
            listy.write_text("[1, 2]")
            assert NodeSettingsLoader.s_Load(listy, "gate").m_is_err()
            app = tmp_path / "a.json"
            app.write_text(json.dumps({"nodes": {"aec": {}}}))
            assert NodeSettingsLoader.s_Load(app, "gate").m_is_err()
            badmode = tmp_path / "m.json"
            badmode.write_text(json.dumps({"mode": "turbo"}))
            assert NodeSettingsLoader.s_Load(badmode, "gate").m_is_err()
            assert NodeSettingsLoader.s_Load(tmp_path / "ghost.json", "gate").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_a_preset_in_the_file_replaces_none_of_its_values(self, tmp_path: Path) -> None:
        """The order of the keys does not decide what is rendered."""
        try:
            path = tmp_path / "p.json"
            keys = SpeechGateParamKeys
            values = {keys.HANGOVER_MS: 900, keys.PRESET: "conversation"}
            path.write_text(json.dumps(values))
            settings = NodeSettingsLoader.s_Load(path, "speech_gate").m_get_data()
            node = SpeechGateNode()
            assert settings is not None and NodeSettingsLoader.s_Apply(node, settings).m_is_ok()
            assert node.m_parameters[keys.HANGOVER_MS] == 900
            assert node.m_parameters[keys.PRESET] == "custom"
            path.write_text(json.dumps({"limit": 40, "preset": "balanced"}))
            settings = NodeSettingsLoader.s_Load(path, "denoise").m_get_data()
            denoise = DenoiseNode()
            assert settings is not None and NodeSettingsLoader.s_Apply(denoise, settings).m_is_ok()
            assert denoise.m_parameters["limit"] == 40
        except Exception:
            raise
        finally:
            pass

    def test_the_mode_is_read_in_any_case(self, tmp_path: Path) -> None:
        """As the API and the app settings read it."""
        try:
            path = tmp_path / "c.json"
            path.write_text(json.dumps({"mode": " ADV "}))
            loaded = NodeSettingsLoader.s_Load(path, "gate").m_get_data()
            assert loaded is not None and loaded.m_mode == NodeConfigMode.ADVANCED
        except Exception:
            raise
        finally:
            pass

    def test_bypass_flag_and_validate_keys(self, tmp_path: Path) -> None:
        """Verify bypassed flag converts to enabled=False and unknown param key is rejected."""
        try:
            p = tmp_path / "b.json"
            p.write_text(
                json.dumps({"bypassed": True, "params": {AecParamKeys.STEP_SIZE: 0.5}})
            )
            settings = NodeSettingsLoader.s_Load(p, "aec").m_get_data()
            assert settings is not None
            assert settings.m_enabled is False
            assert NodeSettingsLoader.s_ValidateKeys(settings, AecParamKeys).m_is_ok()
            settings.m_params["nope"] = 1
            res = NodeSettingsLoader.s_ValidateKeys(settings, AecParamKeys)
            assert res.m_is_err() and "stepSize" in res.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_byte_order_mark_is_read_and_odd_switches_are_refused(self, tmp_path: Path) -> None:
        """A BOM file loads; a switch that is not true or false is an error, not ignored."""
        try:
            path = tmp_path / "bom.json"
            path.write_text(json.dumps({"enabled": False}), encoding="utf-8-sig")
            loaded = NodeSettingsLoader.s_Load(path, "gate").m_get_data()
            assert loaded is not None and loaded.m_enabled is False
            for flags in ({"enabled": 0}, {"enabled": "false"}, {"bypassed": 1}):
                path.write_text(json.dumps(flags))
                assert NodeSettingsLoader.s_Load(path, "gate").m_is_err()
        except Exception:
            raise
        finally:
            pass
