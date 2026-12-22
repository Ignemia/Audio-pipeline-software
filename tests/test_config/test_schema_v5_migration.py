"""Settings V4 to V5: the RNNoise / DeepFilterNet denoise values become the M16 set."""

from src.config import SettingsSchemaConstants, SettingsSchemaMigrator


class TestSchemaV4ToV5Migration:
    """Old engine names, "Off", limits and dead keys are migrated; other nodes are untouched."""

    @staticmethod
    def c_Migrate(params: dict[str, object]) -> dict[str, dict[str, object]]:
        """Migrate a V4 document holding these denoise params plus one other node."""
        try:
            document: dict[str, object] = {
                "schema_version": SettingsSchemaConstants.SCHEMA_V4,
                "nodes": {
                    "denoise": {"enabled": True, "params": dict(params)},
                    "hpf": {"enabled": True, "params": {"cutoff": 99}},
                },
            }
            result = SettingsSchemaMigrator.s_Migrate(document)
            assert result.m_is_ok()
            data = result.m_get_data()
            assert data is not None and data["schema_version"] == 5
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
                "adapter",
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
