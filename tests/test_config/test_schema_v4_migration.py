"""Schema V3 -> V4 migration (Task 12-002B): topology and parameter refresh."""

from copy import deepcopy

import pytest

from src.config import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
)
from src.dsp_core import StatusCode
from tests.support.v4_migration_test_data import V4MigrationTestData


class TestSchemaV3ToV4Migration:
    """Topology chain-in and factory-param refresh, preserving anything the user changed."""

    def test_untouched_v3_test_env_doc_upgrades_topology_and_refreshes_params(self) -> None:
        """Verify untouched V3 test-env settings upgrade topology and refresh defaults."""
        try:
            data = V4MigrationTestData
            raw = data.c_V3Doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
            before = deepcopy(raw)
            assert SettingsSchemaMigrator.s_NeedsMigration(raw) is True

            migrated = data.c_MigrateOk(raw)

            assert raw == before
            assert (
                migrated[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert SettingsSchemaMigrator.s_NeedsMigration(migrated) is False
            assert data.c_ActiveNodes(migrated) == data.V4_TEST_ENV_NODES
            assert data.c_EdgePairs(migrated) == data.V4_TEST_ENV_EDGES
            assert data.c_ParamsOf(migrated, "comp") == data.COMP_DEFAULTS
            assert data.c_ParamsOf(migrated, "limiter") == data.LIMITER_DEFAULTS
            assert migrated[SettingsJsonKeys.LAYOUT] == raw[SettingsJsonKeys.LAYOUT]
        except Exception:
            raise
        finally:
            pass

    def test_permuted_v3_test_env_topology_still_upgrades(self) -> None:
        """Verify permuted V3 active nodes and edge order still recognize default upgrade."""
        try:
            data = V4MigrationTestData
            raw = data.c_V3Doc(
                active=("output", "gate", "input", "aec"),
                edges=(("gate", "output"), ("input", "aec"), ("aec", "gate")),
            )
            migrated = data.c_MigrateOk(raw)
            assert data.c_ActiveNodes(migrated) == data.V4_TEST_ENV_NODES
            assert data.c_EdgePairs(migrated) == data.V4_TEST_ENV_EDGES
        except Exception:
            raise
        finally:
            pass

    def test_customized_topologies_are_preserved(self) -> None:
        """Verify custom V3 graph wiring survives V4 migration untouched."""
        try:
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
                migrated = data.c_MigrateOk(data.c_V3Doc(active=active, edges=edges))
                assert data.c_ActiveNodes(migrated) == list(active)
                assert data.c_EdgePairs(migrated) == list(edges)
        except Exception:
            raise
        finally:
            pass

    def test_full_workstation_v3_doc_keeps_topology_but_refreshes_params(self) -> None:
        """Verify full workstation V3 keeps wiring while refreshing comp/limiter params."""
        try:
            data = V4MigrationTestData
            full_nodes = DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
            full_edges = DefaultSettingsFactory.DEFAULT_EDGE_CHAIN
            raw = data.c_V3Doc(
                active=full_nodes,
                edges=full_edges,
                comp=data.LEGACY_COMP,
                limiter=data.LEGACY_LIMITER,
            )
            migrated = data.c_MigrateOk(raw)
            assert data.c_ActiveNodes(migrated) == list(full_nodes)
            assert data.c_EdgePairs(migrated) == list(full_edges)
            assert data.c_ParamsOf(migrated, "comp") == data.COMP_DEFAULTS
        except Exception:
            raise
        finally:
            pass

    def test_tuned_params_survive_and_new_keys_are_backfilled(self) -> None:
        """Verify user-tuned parameters survive migration while new V4 keys backfill."""
        try:
            data = V4MigrationTestData
            comp = {**data.LEGACY_COMP, "thresh": -18.0}
            limiter = {**data.LEGACY_LIMITER, "ceiling": -3.0}
            migrated = data.c_MigrateOk(data.c_V3Doc(comp=comp, limiter=limiter))
            comp_out = data.c_ParamsOf(migrated, "comp")
            limiter_out = data.c_ParamsOf(migrated, "limiter")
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
        except Exception:
            raise
        finally:
            pass

    def test_partial_legacy_params_are_not_refreshed_but_backfilled(self) -> None:
        """Verify partial V3 param dicts preserve user subset and backfill missing V4 keys."""
        try:
            data = V4MigrationTestData
            partial = {"thresh": -20.0, "ratio": 3.5, "makeup": 4.0}
            migrated = data.c_MigrateOk(data.c_V3Doc(comp=partial))
            out = data.c_ParamsOf(migrated, "comp")
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
            assert out["makeup"] == 4.0
            assert out["knee"] == defaults["knee"]
            assert set(out) == set(defaults)
        except Exception:
            raise
        finally:
            pass

    def test_value_types_are_matched_strictly(self) -> None:
        """Verify legacy match checks strict Python value types without coercion."""
        try:
            data = V4MigrationTestData
            limiter_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["limiter"]
            comp_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
            for key, bad in (("truePeak", 1), ("reactionMode", "FAST"), ("ceiling", "-1.0")):
                limiter = {**data.LEGACY_LIMITER, key: bad}
                out = data.c_ParamsOf(
                    data.c_MigrateOk(data.c_V3Doc(limiter=limiter)), "limiter"
                )
                assert out["release"] == 40
                assert out[key] == bad
                assert out["holdMs"] == limiter_defaults["holdMs"]
            for key, bad in (("release", True), ("thresh", "-20"), ("makeup", float("nan"))):
                comp = {**data.LEGACY_COMP, key: bad}
                out = data.c_ParamsOf(data.c_MigrateOk(data.c_V3Doc(comp=comp)), "comp")
                assert out["lookahead"] == 1.5
                assert out["detectMode"] == comp_defaults["detectMode"]
        except Exception:
            raise
        finally:
            pass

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
        """Verify malformed section shapes never crash V3->V4 migration."""
        try:
            raw = V4MigrationTestData.c_V3Doc()
            raw.update(mutation)
            migrated = V4MigrationTestData.c_MigrateOk(raw)
            assert (
                migrated[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
        except Exception:
            raise
        finally:
            pass

    def test_dom_style_node_ids_are_found(self) -> None:
        """Verify legacy DOM-prefixed node-comp keys match V4 migration cleanly."""
        try:
            data = V4MigrationTestData
            raw = data.c_V3Doc()
            raw[SettingsJsonKeys.NODES] = {
                "node-comp": {SettingsJsonKeys.PARAMS: deepcopy(data.LEGACY_COMP)}
            }
            migrated = data.c_MigrateOk(raw)
            assert data.c_ParamsOf(migrated, "node-comp") == data.COMP_DEFAULTS
        except Exception:
            raise
        finally:
            pass

    def test_migration_is_idempotent(self) -> None:
        """Verify migrating an already-migrated document returns an identical payload."""
        try:
            data = V4MigrationTestData
            raw = data.c_V3Doc(comp=data.LEGACY_COMP, limiter=data.LEGACY_LIMITER)
            once = data.c_MigrateOk(raw)
            twice = data.c_MigrateOk(once)
            assert twice == once
        except Exception:
            raise
        finally:
            pass

    def test_every_legacy_version_chain_lands_on_current_and_future_is_rejected(self) -> None:
        """Verify v0..v4 all migrate to CURRENT_SCHEMA_VERSION and future versions error."""
        try:
            for version in (
                SettingsSchemaConstants.SCHEMA_V0,
                SettingsSchemaConstants.SCHEMA_V1,
                SettingsSchemaConstants.SCHEMA_V2,
                SettingsSchemaConstants.SCHEMA_V3,
                SettingsSchemaConstants.SCHEMA_V4,
            ):
                migrated = V4MigrationTestData.c_MigrateOk(
                    {SettingsJsonKeys.SCHEMA_VERSION: version}
                )
                assert (
                    migrated[SettingsJsonKeys.SCHEMA_VERSION]
                    == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
                )
            future = SettingsSchemaMigrator.s_Migrate(
                {SettingsJsonKeys.SCHEMA_VERSION: V4MigrationTestData.FUTURE_VERSION}
            )
            assert future.m_is_err() and future.m_get_code() == StatusCode.INVALID_PARAMETER
        except Exception:
            raise
        finally:
            pass
