"""Schema V3 -> V4 migration (Task 12-002B): comp/limiter params, test-env topology, persistence."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from src.config.schema import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UserSettingsDocument,
)
from src.config.state_store import PipelineStateStoreService
from src.config.storage import LocalJsonSettingsRepository
from src.dsp_core import StatusCode
from src.dsp_graph import GraphEdge
from src.dsp_nodes.compressor import CompressorNode, CompressorPresetCatalog
from src.dsp_nodes.limiter import LimiterPresetCatalog, PeakLimiterNode


class V4MigrationTestData:
    """Persisted V3 factory values (ints exactly as the V3 app wrote them) and doc builders."""

    V3_TEST_ENV_NODES: tuple = ("input", "aec", "gate", "output")
    V3_TEST_ENV_EDGES: tuple = (("input", "aec"), ("aec", "gate"), ("gate", "output"))
    V4_TEST_ENV_NODES: list = ["input", "aec", "gate", "comp", "limiter", "output"]
    V4_TEST_ENV_EDGES: list = [
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "comp"),
        ("comp", "limiter"),
        ("limiter", "output"),
    ]
    LEGACY_COMP: dict = {
        "thresh": -20.0,
        "ratio": 3.5,
        "knee": 6.0,
        "attack": 12.0,
        "release": 100,
        "lookahead": 1.5,
        "makeup": 4.0,
        "whisperBoost": 6.0,
        "yellTame": 50,
        "targetVol": 0.0,
    }
    LEGACY_LIMITER: dict = {
        "ceiling": -1.0,
        "release": 40,
        "lookahead": 1.5,
        "reactionMode": "fast",
        "truePeak": True,
    }
    COMP_ID: str = "comp"
    LIMITER_ID: str = "limiter"
    NODE_POSITIONS: dict = {
        "node-comp": {"x": 40.0, "y": 380.0},
        "node-gate": {"x": 480.0, "y": 70},
    }
    COMP_DEFAULTS: dict = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
    LIMITER_DEFAULTS: dict = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["limiter"]
    FUTURE_VERSION: int = 5

    @classmethod
    def v3_doc(
        cls,
        active: tuple | list = V3_TEST_ENV_NODES,
        edges: tuple | list = V3_TEST_ENV_EDGES,
        comp: object = None,
        limiter: object = None,
    ) -> dict[str, object]:
        nodes: dict[str, object] = {}
        if comp is not None:
            nodes[cls.COMP_ID] = {SettingsJsonKeys.PARAMS: deepcopy(comp)}
        if limiter is not None:
            nodes[cls.LIMITER_ID] = {SettingsJsonKeys.PARAMS: deepcopy(limiter)}
        return {
            SettingsJsonKeys.SCHEMA_VERSION: SettingsSchemaConstants.SCHEMA_V3,
            SettingsJsonKeys.GRAPH: {
                SettingsJsonKeys.ACTIVE_NODES: list(active),
                SettingsJsonKeys.EDGES: [GraphEdge(s, d).m_to_dict() for s, d in edges],
            },
            SettingsJsonKeys.LAYOUT: {
                SettingsJsonKeys.NODE_POSITIONS: deepcopy(cls.NODE_POSITIONS),
            },
            SettingsJsonKeys.NODES: nodes,
        }

    @classmethod
    def migrate_ok(cls, raw: dict[str, object]) -> dict[str, object]:
        res = SettingsSchemaMigrator.migrate(raw)
        assert res.m_is_ok()
        data = res.m_get_data()
        assert data is not None
        return data

    @classmethod
    def params_of(cls, migrated: dict[str, object], node_id: str) -> dict[str, object]:
        nodes = migrated[SettingsJsonKeys.NODES]
        assert isinstance(nodes, dict)
        entry = nodes[node_id]
        assert isinstance(entry, dict)
        params = entry[SettingsJsonKeys.PARAMS]
        assert isinstance(params, dict)
        return params

    @classmethod
    def edge_pairs(cls, migrated: dict[str, object]) -> list[tuple[str, str]]:
        doc = UserSettingsDocument.from_dict(migrated).m_get_data()
        assert doc is not None
        return [(e.m_get_source_id(), e.m_get_target_id()) for e in doc.get_edges()]

    @classmethod
    def active_nodes(cls, migrated: dict[str, object]) -> list[str]:
        graph = migrated[SettingsJsonKeys.GRAPH]
        assert isinstance(graph, dict)
        active = graph[SettingsJsonKeys.ACTIVE_NODES]
        assert isinstance(active, list)
        return list(active)


class TestSchemaV3ToV4Migration:
    """Topology chain-in and factory-param refresh, preserving anything the user changed."""

    def test_untouched_v3_test_env_doc_upgrades_topology_and_refreshes_params(self) -> None:
        data = V4MigrationTestData
        raw = data.v3_doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
        before = deepcopy(raw)
        assert SettingsSchemaMigrator.needs_migration(raw) is True

        migrated = data.migrate_ok(raw)

        assert raw == before
        assert (
            migrated[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )
        assert SettingsSchemaMigrator.needs_migration(migrated) is False
        assert data.active_nodes(migrated) == data.V4_TEST_ENV_NODES
        assert data.edge_pairs(migrated) == data.V4_TEST_ENV_EDGES
        assert data.params_of(migrated, "comp") == data.COMP_DEFAULTS
        assert data.params_of(migrated, "limiter") == data.LIMITER_DEFAULTS
        assert migrated[SettingsJsonKeys.LAYOUT] == raw[SettingsJsonKeys.LAYOUT]

    def test_permuted_v3_test_env_topology_still_upgrades(self) -> None:
        data = V4MigrationTestData
        raw = data.v3_doc(
            active=("output", "gate", "input", "aec"),
            edges=(("gate", "output"), ("input", "aec"), ("aec", "gate")),
        )
        migrated = data.migrate_ok(raw)
        assert data.active_nodes(migrated) == data.V4_TEST_ENV_NODES
        assert data.edge_pairs(migrated) == data.V4_TEST_ENV_EDGES

    def test_customized_topologies_are_preserved(self) -> None:
        data = V4MigrationTestData
        cases = (
            (("input", "gate", "output"), (("input", "gate"), ("gate", "output"))),
            (
                ("input", "aec", "gate", "eq", "output"),
                (("input", "aec"), ("aec", "gate"), ("gate", "eq"), ("eq", "output")),
            ),
            (("input", "aec", "gate", "output"), (("input", "aec"), ("aec", "output"))),
        )
        for active, edges in cases:
            migrated = data.migrate_ok(data.v3_doc(active=active, edges=edges))
            assert data.active_nodes(migrated) == list(active)
            assert data.edge_pairs(migrated) == list(edges)

    def test_full_workstation_v3_doc_keeps_topology_but_refreshes_params(self) -> None:
        data = V4MigrationTestData
        full_nodes = DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
        full_edges = DefaultSettingsFactory.DEFAULT_EDGE_CHAIN
        raw = data.v3_doc(
            active=full_nodes,
            edges=full_edges,
            comp=data.LEGACY_COMP,
            limiter=data.LEGACY_LIMITER,
        )
        migrated = data.migrate_ok(raw)
        assert data.active_nodes(migrated) == list(full_nodes)
        assert data.edge_pairs(migrated) == list(full_edges)
        assert data.params_of(migrated, "comp") == data.COMP_DEFAULTS

    def test_tuned_params_survive_and_new_keys_are_backfilled(self) -> None:
        data = V4MigrationTestData
        comp = {**data.LEGACY_COMP, "thresh": -18.0}
        limiter = {**data.LEGACY_LIMITER, "ceiling": -3.0}
        migrated = data.migrate_ok(data.v3_doc(comp=comp, limiter=limiter))
        comp_out = data.params_of(migrated, "comp")
        limiter_out = data.params_of(migrated, "limiter")
        comp_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
        limiter_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["limiter"]

        for key, value in comp.items():
            assert comp_out[key] == value
        for key in ("detectMode", "rmsWindowMs", "sidechainHpfHz", "autoRelease"):
            assert comp_out[key] == comp_defaults[key]
        for key, value in limiter.items():
            assert limiter_out[key] == value
        for key in ("holdMs", "autoRelease"):
            assert limiter_out[key] == limiter_defaults[key]

    def test_partial_legacy_params_are_not_refreshed_but_backfilled(self) -> None:
        data = V4MigrationTestData
        partial = {"thresh": -20.0, "ratio": 3.5, "makeup": 4.0}
        migrated = data.migrate_ok(data.v3_doc(comp=partial))
        out = data.params_of(migrated, "comp")
        defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
        assert out["makeup"] == 4.0
        assert out["knee"] == defaults["knee"]
        assert set(out) == set(defaults)

    def test_value_types_are_matched_strictly(self) -> None:
        data = V4MigrationTestData
        limiter_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["limiter"]
        comp_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
        for key, bad in (("truePeak", 1), ("reactionMode", "FAST"), ("ceiling", "-1.0")):
            limiter = {**data.LEGACY_LIMITER, key: bad}
            out = data.params_of(data.migrate_ok(data.v3_doc(limiter=limiter)), "limiter")
            assert out["release"] == 40
            assert out[key] == bad
            assert out["holdMs"] == limiter_defaults["holdMs"]
        for key, bad in (("release", True), ("thresh", "-20"), ("makeup", float("nan"))):
            comp = {**data.LEGACY_COMP, key: bad}
            out = data.params_of(data.migrate_ok(data.v3_doc(comp=comp)), "comp")
            assert out["lookahead"] == 1.5
            assert out["detectMode"] == comp_defaults["detectMode"]

    @pytest.mark.parametrize(
        "mutation",
        [
            {SettingsJsonKeys.NODES: []},
            {SettingsJsonKeys.NODES: {"comp": 5, "limiter": None}},
            {SettingsJsonKeys.NODES: {"comp": {SettingsJsonKeys.PARAMS: []}}},
            {SettingsJsonKeys.NODES: {"limiter": {SettingsJsonKeys.PARAMS: None}}},
            {SettingsJsonKeys.GRAPH: "not-a-dict"},
            {SettingsJsonKeys.GRAPH: {SettingsJsonKeys.ACTIVE_NODES: "bad"}},
            {SettingsJsonKeys.GRAPH: {SettingsJsonKeys.ACTIVE_NODES: [1, None]}},
        ],
    )
    def test_garbage_sections_do_not_crash(self, mutation: dict[str, object]) -> None:
        raw = V4MigrationTestData.v3_doc()
        raw.update(mutation)
        migrated = V4MigrationTestData.migrate_ok(raw)
        assert (
            migrated[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )

    def test_dom_style_node_ids_are_found(self) -> None:
        data = V4MigrationTestData
        raw = data.v3_doc()
        raw[SettingsJsonKeys.NODES] = {
            "node-comp": {SettingsJsonKeys.PARAMS: deepcopy(data.LEGACY_COMP)}
        }
        migrated = data.migrate_ok(raw)
        assert data.params_of(migrated, "node-comp") == data.COMP_DEFAULTS

    def test_migration_is_idempotent(self) -> None:
        data = V4MigrationTestData
        raw = data.v3_doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
        once = data.migrate_ok(raw)
        twice = data.migrate_ok(once)
        assert twice == once

    def test_every_legacy_version_chain_lands_on_current_and_future_is_rejected(self) -> None:
        for version in (
            SettingsSchemaConstants.SCHEMA_V0,
            SettingsSchemaConstants.SCHEMA_V1,
            SettingsSchemaConstants.SCHEMA_V2,
            SettingsSchemaConstants.SCHEMA_V3,
        ):
            migrated = V4MigrationTestData.migrate_ok({SettingsJsonKeys.SCHEMA_VERSION: version})
            assert (
                migrated[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
        future = SettingsSchemaMigrator.migrate(
            {SettingsJsonKeys.SCHEMA_VERSION: V4MigrationTestData.FUTURE_VERSION}
        )
        assert future.m_is_err() and future.m_get_code() == StatusCode.INVALID_PARAMETER


class TestSchemaV4FactoryDefaults:
    """Config-layer literals must mirror the real nodes (config cannot import node packages)."""

    def test_factory_defaults_equal_node_defaults_and_calibrated_presets(self) -> None:
        defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
        assert defaults["comp"] == CompressorNode().m_get_all_parameters()
        assert defaults["comp"] == CompressorPresetCatalog.s_GetPreset("balanced")
        assert defaults["limiter"] == PeakLimiterNode().m_get_all_parameters()
        assert defaults["limiter"] == LimiterPresetCatalog.s_GetPreset("gamer_scream")

    def test_legacy_fingerprints_are_subsets_of_v4_key_sets(self) -> None:
        defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
        assert set(SettingsSchemaMigrator.V3_LEGACY_COMP_PARAMS) <= set(defaults["comp"])
        assert set(SettingsSchemaMigrator.V3_LEGACY_LIMITER_PARAMS) <= set(defaults["limiter"])
        legacy_keys = SettingsSchemaMigrator.V3_LEGACY_COMP_PARAMS
        v4_values = {key: defaults["comp"][key] for key in legacy_keys}
        assert v4_values != legacy_keys

    def test_migrated_and_factory_params_apply_to_real_nodes_without_rejection(self) -> None:
        data = V4MigrationTestData
        tuned_comp = {**data.LEGACY_COMP, "thresh": -18.0}
        tuned_limiter = {**data.LEGACY_LIMITER, "ceiling": -3.0}
        for comp, limiter in (
            (data.LEGACY_COMP, data.LEGACY_LIMITER),
            (tuned_comp, tuned_limiter),
            ({}, {}),
        ):
            migrated = data.migrate_ok(data.v3_doc(comp=comp or None, limiter=limiter or None))
            doc = UserSettingsDocument.from_dict(migrated).m_get_data()
            assert doc is not None
            comp_params = doc.get_nodes()["comp"].get_params()
            limiter_params = doc.get_nodes()["limiter"].get_params()
            assert CompressorNode().m_apply_parameter_batch(comp_params).m_is_ok()
            assert PeakLimiterNode().m_apply_parameter_batch(limiter_params).m_is_ok()


class TestSchemaV4Persistence:
    """A V3 settings.json on disk is migrated on load and rewritten as V4 with a V3 backup."""

    def test_v3_file_on_disk_loads_as_v4_and_state_store_rewrites_with_v3_backup(
        self,
        tmp_path: Path,
    ) -> None:
        data = V4MigrationTestData
        repo = LocalJsonSettingsRepository(config_dir=tmp_path)
        raw = data.v3_doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
        repo.get_settings_path().write_text(json.dumps(raw), encoding="utf-8")

        outcome = repo.load().m_get_data()
        assert outcome is not None
        assert outcome.was_migrated() is True
        assert outcome.get_document().get_active_nodes() == data.V4_TEST_ENV_NODES

        store = PipelineStateStoreService(repository=repo)
        assert store.initialize().m_is_ok()
        on_disk = json.loads(repo.get_settings_path().read_text(encoding="utf-8"))
        assert (
            on_disk[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )
        assert on_disk[SettingsJsonKeys.GRAPH][SettingsJsonKeys.ACTIVE_NODES] == (
            data.V4_TEST_ENV_NODES
        )
        comp_disk = on_disk[SettingsJsonKeys.NODES]["comp"][SettingsJsonKeys.PARAMS]
        assert comp_disk == DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]

        backup = json.loads(repo.get_backup_path().read_text(encoding="utf-8"))
        assert backup[SettingsJsonKeys.SCHEMA_VERSION] == SettingsSchemaConstants.SCHEMA_V3
        assert store.shutdown().m_is_ok()
