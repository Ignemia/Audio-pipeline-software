"""Persisted V3 factory values and doc builders for V3->V4 migration tests."""

from copy import deepcopy

from src.config import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UserSettingsDocument,
)
from src.dsp_graph import GraphEdge


class V4MigrationTestData:
    """Persisted V3 factory values (ints exactly as the V3 app wrote them) and doc builders."""

    V3_TEST_ENV_NODES: tuple[str, ...] = ("input", "aec", "gate", "output")
    V3_TEST_ENV_EDGES: tuple[tuple[str, str], ...] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "output"),
    )
    V4_TEST_ENV_NODES: list[str] = ["input", "aec", "gate", "comp", "limiter", "output"]
    V4_TEST_ENV_EDGES: list[tuple[str, str]] = [
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "comp"),
        ("comp", "limiter"),
        ("limiter", "output"),
    ]
    LEGACY_COMP: dict[str, object] = {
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
    LEGACY_LIMITER: dict[str, object] = {
        "ceiling": -1.0,
        "release": 40,
        "lookahead": 1.5,
        "reactionMode": "fast",
        "truePeak": True,
    }
    COMP_ID: str = "comp"
    LIMITER_ID: str = "limiter"
    NODE_POSITIONS: dict[str, dict[str, float]] = {
        "node-comp": {"x": 40.0, "y": 380.0},
        "node-gate": {"x": 480.0, "y": 70.0},
    }
    # The same places, moved apart for the larger cards of schema 9.
    SPREAD_LAYOUT: dict[str, dict[str, dict[str, float]]] = {
        "node_positions": {
            "node-comp": {"x": 57.0, "y": 404.5},
            "node-gate": {"x": 598.4, "y": 40.0},
        }
    }
    COMP_DEFAULTS: dict[str, object] = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["comp"]
    LIMITER_DEFAULTS: dict[str, object] = DefaultSettingsFactory.DEFAULT_NODE_PARAMS["limiter"]
    FUTURE_VERSION: int = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION + 1

    @classmethod
    def c_V3Doc(
        cls,
        active: tuple[str, ...] | list[str] = V3_TEST_ENV_NODES,
        edges: tuple[tuple[str, str], ...] | list[tuple[str, str]] = V3_TEST_ENV_EDGES,
        comp: object = None,
        limiter: object = None,
    ) -> dict[str, object]:
        """Build synthetic V3 settings dictionary with optional node params."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_MigrateOk(cls, raw: dict[str, object]) -> dict[str, object]:
        """Run schema migrator and assert non-empty successful dictionary output."""
        try:
            res = SettingsSchemaMigrator.s_Migrate(raw)
            assert res.m_is_ok()
            data = res.m_get_data()
            assert data is not None
            return data
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_ParamsOf(cls, migrated: dict[str, object], node_id: str) -> dict[str, object]:
        """Extract parameter dict for ``node_id`` from migrated settings dict."""
        try:
            nodes = migrated[SettingsJsonKeys.NODES]
            assert isinstance(nodes, dict)
            entry = nodes[node_id]
            assert isinstance(entry, dict)
            params = entry[SettingsJsonKeys.PARAMS]
            assert isinstance(params, dict)
            return params
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_EdgePairs(cls, migrated: dict[str, object]) -> list[tuple[str, str]]:
        """Parse migrated dict into UserSettingsDocument and return (source, target) tuples."""
        try:
            doc = UserSettingsDocument.s_FromDict(migrated).m_get_data()
            assert doc is not None
            return [(e.m_get_source_id(), e.m_get_target_id()) for e in doc.m_get_edges()]
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_ActiveNodes(cls, migrated: dict[str, object]) -> list[str]:
        """Extract active_nodes list from migrated settings graph section."""
        try:
            graph = migrated[SettingsJsonKeys.GRAPH]
            assert isinstance(graph, dict)
            active = graph[SettingsJsonKeys.ACTIVE_NODES]
            assert isinstance(active, list)
            return list(active)
        except Exception:
            raise
        finally:
            pass
