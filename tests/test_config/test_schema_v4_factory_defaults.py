"""Factory-default parity tests for V4 settings schema."""

from itertools import pairwise

import pytest

from src.app.default_pipeline_catalog import DefaultPipelineCatalog
from src.config import (
    DefaultSettingsFactory,
    SettingsUpgradeV2,
    SettingsUpgradeV3,
    UserSettingsDocument,
)
from src.dsp_nodes.compressor import CompressorNode, CompressorPresetCatalog
from src.dsp_nodes.limiter import LimiterPresetCatalog, PeakLimiterNode
from tests.support.v4_migration_test_data import V4MigrationTestData

# Parameters the app starts with on purpose with another value than the bare node.
INTENDED_DIFFERENCES: dict[str, dict[str, object]] = {"gate": {"lookaheadMs": 20.0}}


class TestSchemaV4FactoryDefaults:
    """Config-layer literals must mirror the real nodes (config cannot import node packages)."""

    def test_factory_defaults_equal_node_defaults_and_calibrated_presets(self) -> None:
        """Verify config defaults exactly match CompressorNode and PeakLimiterNode defaults."""
        try:
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            assert defaults["comp"] == CompressorNode().m_get_all_parameters()
            assert defaults["comp"] == CompressorPresetCatalog.c_GetPreset("balanced")
            assert defaults["limiter"] == PeakLimiterNode().m_get_all_parameters()
            assert defaults["limiter"] == LimiterPresetCatalog.c_GetPreset("gamer_scream")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS)
    def test_factory_defaults_equal_the_real_node_defaults(self, node_id: str) -> None:
        """Verify no copied value of a node drifted, apart from the intended differences."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            node = graph.m_get_node(node_id).m_get_data()
            assert node is not None
            expected = {**node.m_get_all_parameters(), **INTENDED_DIFFERENCES.get(node_id, {})}
            assert DefaultSettingsFactory.DEFAULT_NODE_PARAMS[node_id] == expected
        except Exception:
            raise
        finally:
            pass

    def test_legacy_fingerprints_are_subsets_of_v4_key_sets(self) -> None:
        """Verify V3 legacy fingerprint key sets remain strict subsets of V4 keys."""
        try:
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            assert set(SettingsUpgradeV3.OLD_COMP_PARAMS) <= set(defaults["comp"])
            assert set(SettingsUpgradeV3.OLD_LIMITER_PARAMS) <= set(
                defaults["limiter"]
            )
            legacy_keys = SettingsUpgradeV3.OLD_COMP_PARAMS
            v4_values = {key: defaults["comp"][key] for key in legacy_keys}
            assert v4_values != legacy_keys
        except Exception:
            raise
        finally:
            pass

    def test_migrated_and_factory_params_apply_to_real_nodes_without_rejection(self) -> None:
        """Verify migrated compressor and limiter dicts apply cleanly to real DSP nodes."""
        try:
            data = V4MigrationTestData
            tuned_comp = {**data.LEGACY_COMP, "thresh": -18.0}
            tuned_limiter = {**data.LEGACY_LIMITER, "ceiling": -3.0}
            for comp, limiter in (
                (data.LEGACY_COMP, data.LEGACY_LIMITER),
                (tuned_comp, tuned_limiter),
                ({}, {}),
            ):
                migrated = data.c_MigrateOk(
                    data.c_V3Doc(comp=comp or None, limiter=limiter or None)
                )
                doc = UserSettingsDocument.s_FromDict(migrated).m_get_data()
                assert doc is not None
                comp_params = doc.m_get_nodes()["comp"].m_get_params()
                limiter_params = doc.m_get_nodes()["limiter"].m_get_params()
                assert CompressorNode().m_apply_parameter_batch(comp_params).m_is_ok()
                assert PeakLimiterNode().m_apply_parameter_batch(limiter_params).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [2, 3])
    def test_a_new_default_does_not_change_an_old_upgrade_step(
        self, version: int, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each step leads to the values it was released with, whatever the app starts with now."""
        try:
            document: dict[str, object] = {
                "schema_version": version,
                "nodes": {
                    "gate": {"params": dict(SettingsUpgradeV2.OLD_GATE_PARAMS)},
                    "comp": {"params": dict(SettingsUpgradeV3.OLD_COMP_PARAMS)},
                    "limiter": {"params": dict(SettingsUpgradeV3.OLD_LIMITER_PARAMS)},
                    "denoise": {"params": {"model": "DeepFilterNet", "limit": 40}},
                },
                "graph": {
                    "active_nodes": list(SettingsUpgradeV2.OLD_FULL_NODES),
                    "edges": [
                        {"source_id": source, "target_id": target}
                        for source, target in pairwise(SettingsUpgradeV2.OLD_FULL_NODES)
                    ],
                },
            }
            before = V4MigrationTestData.c_MigrateOk(document)
            for name in ("DEFAULT_ACTIVE_NODE_IDS", "DEFAULT_EDGE_CHAIN"):
                monkeypatch.setattr(DefaultSettingsFactory, name, ())
            monkeypatch.setattr(
                DefaultSettingsFactory,
                "DEFAULT_NODE_PARAMS",
                {node_id: {"renamed": 1} for node_id in DefaultSettingsFactory.DEFAULT_NODE_PARAMS},
            )
            assert V4MigrationTestData.c_MigrateOk(document) == before
        except Exception:
            raise
        finally:
            pass
