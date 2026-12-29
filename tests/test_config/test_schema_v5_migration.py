"""Settings V4 to V6: old denoise values become the M16 set, and the card becomes a device."""

from src.config import SettingsSchemaConstants, SettingsSchemaMigrator
from src.dsp_nodes.denoise import DenoiseConstants


class TestSchemaV4ToV5Migration:
    """Old engine names, "Off", limits and dead keys are migrated; other nodes are untouched."""

    @staticmethod
    def c_Migrate(
        params: dict[str, object], version: int = SettingsSchemaConstants.SCHEMA_V4
    ) -> dict[str, dict[str, object]]:
        """Migrate a document holding these denoise params plus one other node."""
        try:
            document: dict[str, object] = {
                "schema_version": version,
                "nodes": {
                    "denoise": {"enabled": True, "params": dict(params)},
                    "hpf": {"enabled": True, "params": {"cutoff": 99}},
                },
            }
            result = SettingsSchemaMigrator.s_Migrate(document)
            assert result.m_is_ok()
            data = result.m_get_data()
            assert data is not None
            assert data["schema_version"] == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            nodes = data["nodes"]
            assert isinstance(nodes, dict)
            return nodes
        except Exception:
            raise
        finally:
            pass

    def test_v4_denoise_values(self) -> None:
        """RNNoise and DeepFilterNet become Automatic; the strength and its preset are kept."""
        try:
            old: dict[str, object] = {
                "model": "DeepFilterNet",
                "limit": 42,
                "quality": "int8",
                "hopSize": "10 ms",
                "sampleLength": "5 seconds",
                "vadThresh": 0.4,
            }
            nodes = self.c_Migrate(old)
            params = nodes["denoise"]["params"]
            assert isinstance(params, dict)
            assert params["model"] == "auto"
            assert params["limit"] == 42.0 and params["preset"] == "strong"
            assert set(params) == {
                "model",
                "limit",
                "preset",
                "failPolicy",
                "stabilityMs",
                "device",
                "gpuPriority",
            }
            assert nodes["denoise"]["enabled"] is True
            assert nodes["hpf"]["params"] == {"cutoff": 99}
        except Exception:
            raise
        finally:
            pass

    def test_off_disables_the_node_and_limits_are_clamped(self) -> None:
        """ "Off" keeps the node out of the signal; an out-of-range limit is clamped."""
        try:
            nodes = self.c_Migrate({"model": "Off", "limit": 500})
            assert nodes["denoise"]["enabled"] is False
            params = nodes["denoise"]["params"]
            assert isinstance(params, dict)
            assert params["model"] == "auto" and params["limit"] == 60.0
        except Exception:
            raise
        finally:
            pass

    def test_stability_buffer_changes_only_where_nobody_could_choose_it(self) -> None:
        """KD-073: a saved 0 ms may be a choice and stays; older documents get the new 20 ms."""
        try:
            older = self.c_Migrate({"model": "RNNoise"})["denoise"]["params"]
            assert isinstance(older, dict)
            assert older["stabilityMs"] == DenoiseConstants.DEFAULT_STABILITY_MS == 20.0
            saved: dict[str, object] = {"model": "auto", "stabilityMs": 0.0}
            kept = self.c_Migrate(saved, SettingsSchemaConstants.CURRENT_SCHEMA_VERSION)
            assert kept["denoise"]["params"] == saved
        except Exception:
            raise
        finally:
            pass

    def test_v5_card_becomes_a_device(self) -> None:
        """T-16007-05: Inworld keeps a graphics card; DPDFNet moves to the processor."""
        try:
            for model, expected in (("auto", "auto"), ("dpdfnet8", "auto"), ("inworld", "gpu")):
                old: dict[str, object] = {"model": model, "adapter": "1", "limit": 28.0}
                nodes = self.c_Migrate(old, SettingsSchemaConstants.SCHEMA_V5)
                params = nodes["denoise"]["params"]
                assert params == {"model": model, "limit": 28.0, "device": expected}
        except Exception:
            raise
        finally:
            pass
