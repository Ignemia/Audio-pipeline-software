"""Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially."""

from copy import deepcopy
from typing import ClassVar

from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.canvas_layout_upgrader import CanvasLayoutUpgrader
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import UsageProfile
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator.utils import (
    Config_Extract_Edge_Pairs,
    Config_Matches_Legacy_V1_Positions,
    Config_Matches_Topology,
    Config_Matches_V2_Gate_Aec_Coords,
    Config_Upgrade_V0_Flat_Keys,
    Config_Upgrade_V2_Gate_Params,
    Config_Upgrade_V3_Node_Params,
    Config_Upgrade_V4_Denoise,
    Config_Upgrade_V5_Denoise,
    Config_Upgrade_V6_Eq,
    Config_Upgrade_V7_Eq_Preset,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import GraphEdge


class SettingsSchemaMigrator:
    """Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially."""

    LEGACY_V1_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "output")
    LEGACY_V1_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (("input", "output"),)
    V2_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "gate", "aec", "output")
    V2_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "output"),
    )
    V3_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "aec", "gate", "output")
    V3_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "output"),
    )
    V4_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "aec",
        "gate",
        "comp",
        "limiter",
        "output",
    )
    V4_TEST_ENV_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "comp"),
        ("comp", "limiter"),
        ("limiter", "output"),
    )
    V3_LEGACY_COMP_PARAMS: ClassVar[dict[str, object]] = {
        "thresh": -20.0,
        "ratio": 3.5,
        "knee": 6.0,
        "attack": 12.0,
        "release": 100.0,
        "lookahead": 1.5,
        "makeup": 4.0,
        "whisperBoost": 6.0,
        "yellTame": 50.0,
        "targetVol": 0.0,
    }
    V3_LEGACY_LIMITER_PARAMS: ClassVar[dict[str, object]] = {
        "ceiling": -1.0,
        "release": 40.0,
        "lookahead": 1.5,
        "reactionMode": "fast",
        "truePeak": True,
    }
    V2_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    V2_FULL_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "comp"),
        ("comp", "eq"),
        ("eq", "limiter"),
        ("limiter", "output"),
    )
    V2_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-gate": (260.0, 70.0),
        "node-aec": (480.0, 70.0),
        "node-denoise": (700.0, 70.0),
        "node-hpf": (920.0, 70.0),
        "node-anc-input": (40.0, 225.0),
        "node-anc-filter": (260.0, 225.0),
        "node-comp": (40.0, 380.0),
        "node-eq": (260.0, 380.0),
        "node-limiter": (480.0, 380.0),
        "node-output": (700.0, 380.0),
    }
    V2_LEGACY_GATE_PARAMS: ClassVar[dict[str, float]] = {
        "thresh": -42.0,
        "closeThresh": -48.0,
        "hold": 60.0,
        "release": 120.0,
        "floor": -80.0,
    }
    LEGACY_V1_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    LEGACY_V1_FULL_EDGES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "comp"),
        ("comp", "eq"),
        ("eq", "limiter"),
        ("limiter", "output"),
    )
    LEGACY_V1_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (50.0, 70.0),
        "node-aec": (280.0, 210.0),
        "node-anc-input": (50.0, 240.0),
        "node-anc-filter": (280.0, 155.0),
        "node-gate": (280.0, 70.0),
        "node-denoise": (510.0, 70.0),
        "node-hpf": (740.0, 70.0),
        "node-comp": (50.0, 380.0),
        "node-eq": (280.0, 380.0),
        "node-limiter": (510.0, 380.0),
        "node-output": (740.0, 380.0),
    }
    V6_LEGACY_EQ_GAINS: ClassVar[tuple[float, ...]] = (
        -14.0,
        -8.0,
        -5.0,
        -6.0,
        -2.0,
        1.0,
        4.0,
        6.0,
        2.5,
        0.0,
    )
    COORD_MATCH_TOLERANCE: ClassVar[float] = 1e-3

    @staticmethod
    def s_NeedsMigration(raw: dict[str, object]) -> bool:
        """Return True if raw payload has a schema_version older than current."""
        try:
            parsed = NumericClampHelper.s_ParseInt(
                raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
            )
            if parsed is None:
                return False
            return (
                SettingsSchemaConstants.MIN_SCHEMA_VERSION
                <= parsed
                < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV0ToV1(cls, upgraded: dict[str, object]) -> bool:
        """Move legacy v0 flat keys into global; add nodes, graph, layout and ui empty."""
        try:
            Config_Upgrade_V0_Flat_Keys(upgraded)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V1
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV1ToV2(cls, upgraded: dict[str, object]) -> bool:
        """Upgrade untouched v1 default topologies and 5+4 grid coordinates to v2."""
        try:
            from src.api import NodeIdNormalizer

            raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
            if isinstance(raw_graph, dict):
                raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
                raw_edges = raw_graph.get(SettingsJsonKeys.EDGES)
                if isinstance(raw_active, list):
                    norm_active = tuple(
                        NodeIdNormalizer.s_Normalize(nid)
                        for nid in raw_active
                        if isinstance(nid, str) and nid.strip()
                    )
                    edge_pairs = Config_Extract_Edge_Pairs(raw_edges)
                    if Config_Matches_Topology(
                        norm_active,
                        edge_pairs,
                        cls.LEGACY_V1_TEST_ENV_NODES,
                        cls.LEGACY_V1_TEST_ENV_EDGES,
                    ):
                        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V2_TEST_ENV_NODES)
                        raw_graph[SettingsJsonKeys.EDGES] = [
                            GraphEdge(src, dst).m_to_dict() for src, dst in cls.V2_TEST_ENV_EDGES
                        ]
                    elif Config_Matches_Topology(
                        norm_active,
                        edge_pairs,
                        cls.LEGACY_V1_FULL_NODES,
                        cls.LEGACY_V1_FULL_EDGES,
                    ):
                        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V2_FULL_NODES)
                        raw_graph[SettingsJsonKeys.EDGES] = [
                            GraphEdge(src, dst).m_to_dict() for src, dst in cls.V2_FULL_EDGES
                        ]

            raw_layout = upgraded.get(SettingsJsonKeys.LAYOUT)
            if isinstance(raw_layout, dict):
                raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_positions, dict) and Config_Matches_Legacy_V1_Positions(
                    raw_positions, cls.LEGACY_V1_NODE_POSITIONS, cls.COORD_MATCH_TOLERANCE
                ):
                    raw_layout[SettingsJsonKeys.NODE_POSITIONS] = {
                        dom_id: {
                            SettingsJsonKeys.X: place_x,
                            SettingsJsonKeys.Y: place_y,
                        }
                        for dom_id, (place_x, place_y) in cls.V2_NODE_POSITIONS.items()
                    }

            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V2
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV2ToV3(cls, upgraded: dict[str, object]) -> bool:
        """Reorder untouched V2 gate->aec defaults to canonical aec->gate."""
        try:
            from src.api import NodeIdNormalizer

            raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
            if isinstance(raw_graph, dict):
                raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
                raw_edges = raw_graph.get(SettingsJsonKeys.EDGES)
                if isinstance(raw_active, list):
                    norm_active = tuple(
                        NodeIdNormalizer.s_Normalize(nid)
                        for nid in raw_active
                        if isinstance(nid, str) and nid.strip()
                    )
                    edge_pairs = Config_Extract_Edge_Pairs(raw_edges)
                    if Config_Matches_Topology(
                        norm_active,
                        edge_pairs,
                        cls.V2_TEST_ENV_NODES,
                        cls.V2_TEST_ENV_EDGES,
                    ):
                        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V3_TEST_ENV_NODES)
                        raw_graph[SettingsJsonKeys.EDGES] = [
                            GraphEdge(src, dst).m_to_dict() for src, dst in cls.V3_TEST_ENV_EDGES
                        ]
                    elif Config_Matches_Topology(
                        norm_active,
                        edge_pairs,
                        cls.V2_FULL_NODES,
                        cls.V2_FULL_EDGES,
                    ):
                        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = (
                            DefaultSettingsFactory.s_CreateDefaultActiveNodes()
                        )
                        raw_graph[SettingsJsonKeys.EDGES] = [
                            edge.m_to_dict()
                            for edge in DefaultSettingsFactory.s_CreateDefaultEdges()
                        ]

            raw_layout = upgraded.get(SettingsJsonKeys.LAYOUT)
            if isinstance(raw_layout, dict):
                raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_positions, dict) and Config_Matches_V2_Gate_Aec_Coords(
                    raw_positions, cls.V2_NODE_POSITIONS, cls.COORD_MATCH_TOLERANCE
                ):
                    aec_x, aec_y = CanvasLayoutConstants.LEGACY_AEC_PLACE
                    gate_x, gate_y = CanvasLayoutConstants.LEGACY_GATE_PLACE
                    raw_positions[SettingsSchemaConstants.AEC_DOM_ID] = {
                        SettingsJsonKeys.X: aec_x,
                        SettingsJsonKeys.Y: aec_y,
                    }
                    raw_positions[SettingsSchemaConstants.GATE_DOM_ID] = {
                        SettingsJsonKeys.X: gate_x,
                        SettingsJsonKeys.Y: gate_y,
                    }

            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V2_Gate_Params(
                    raw_nodes, cls.V2_LEGACY_GATE_PARAMS, cls.COORD_MATCH_TOLERANCE
                )

            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V3
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV3ToV4(cls, upgraded: dict[str, object]) -> bool:
        """Chain comp/limiter into the untouched V3 test-env graph and refresh factory params."""
        try:
            from src.api import NodeIdNormalizer

            raw_graph = upgraded.get(SettingsJsonKeys.GRAPH)
            if isinstance(raw_graph, dict):
                raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
                if isinstance(raw_active, list):
                    norm_active = tuple(
                        NodeIdNormalizer.s_Normalize(nid)
                        for nid in raw_active
                        if isinstance(nid, str) and nid.strip()
                    )
                    edge_pairs = Config_Extract_Edge_Pairs(raw_graph.get(SettingsJsonKeys.EDGES))
                    if Config_Matches_Topology(
                        norm_active,
                        edge_pairs,
                        cls.V3_TEST_ENV_NODES,
                        cls.V3_TEST_ENV_EDGES,
                    ):
                        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(cls.V4_TEST_ENV_NODES)
                        raw_graph[SettingsJsonKeys.EDGES] = [
                            GraphEdge(src, dst).m_to_dict() for src, dst in cls.V4_TEST_ENV_EDGES
                        ]

            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V3_Node_Params(
                    raw_nodes,
                    SettingsSchemaConstants.COMP_NODE_ID,
                    cls.V3_LEGACY_COMP_PARAMS,
                )
                Config_Upgrade_V3_Node_Params(
                    raw_nodes,
                    SettingsSchemaConstants.LIMITER_NODE_ID,
                    cls.V3_LEGACY_LIMITER_PARAMS,
                )

            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V4
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV4ToV5(cls, upgraded: dict[str, object]) -> bool:
        """Replace the RNNoise / DeepFilterNet denoise parameters with the M16 set."""
        try:
            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V4_Denoise(raw_nodes)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V5
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV5ToV6(cls, upgraded: dict[str, object]) -> bool:
        """Turn "adapter" into "device"; existing users are not asked the first-start question."""
        try:
            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V5_Denoise(raw_nodes)
            raw_global = upgraded.get(SettingsJsonKeys.GLOBAL)
            if isinstance(raw_global, dict):
                raw_global.setdefault(SettingsJsonKeys.USAGE_PROFILE, UsageProfile.SKIPPED.value)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V6
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV6ToV7(cls, upgraded: dict[str, object]) -> bool:
        """Flatten the untouched old EQ curve, spread crowded bands and add slope lists."""
        try:
            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V6_Eq(raw_nodes, cls.V6_LEGACY_EQ_GAINS)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V7
            return True
        except Exception:
            return False
        finally:
            pass

    @classmethod
    def c_UpgradeV7ToV8(cls, upgraded: dict[str, object]) -> bool:
        """Turn a chosen old EQ preset into Custom; the curve stays."""
        try:
            raw_nodes = upgraded.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict):
                Config_Upgrade_V7_Eq_Preset(raw_nodes)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V8
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_ParseSchemaVersion(raw_ver: object) -> ServiceResult[int]:
        """Return the version number; an unreadable, too old or future one is refused."""
        try:
            parsed = NumericClampHelper.s_ParseInt(raw_ver)
            if parsed is None or parsed < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
                message = SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION
            elif parsed > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
                message = SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION
            else:
                return ServiceResult.s_Ok(parsed)
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.INVALID_PARAMETER)
        finally:
            pass

    @staticmethod
    def s_Migrate(raw: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Upgrade legacy schema payloads sequentially or reject invalid/future versions."""
        try:
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_ROOT,
                    code=StatusCode.INVALID_PARAMETER,
                )

            raw_ver = raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
            version = SettingsSchemaMigrator.s_ParseSchemaVersion(raw_ver)
            parsed_ver = version.m_get_data()
            if version.m_is_err() or parsed_ver is None:
                return ServiceResult.s_Err(version.m_get_message(), code=version.m_get_code())

            upgraded = deepcopy(raw)
            upgrade_steps = (
                SettingsSchemaMigrator.c_UpgradeV0ToV1,
                SettingsSchemaMigrator.c_UpgradeV1ToV2,
                SettingsSchemaMigrator.c_UpgradeV2ToV3,
                SettingsSchemaMigrator.c_UpgradeV3ToV4,
                SettingsSchemaMigrator.c_UpgradeV4ToV5,
                SettingsSchemaMigrator.c_UpgradeV5ToV6,
                SettingsSchemaMigrator.c_UpgradeV6ToV7,
                SettingsSchemaMigrator.c_UpgradeV7ToV8,
                CanvasLayoutUpgrader.s_UpgradeV8ToV9,
            )
            for run_upgrade in upgrade_steps[parsed_ver:]:
                if not run_upgrade(upgraded):
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_MIGRATION_FAILED, code=StatusCode.ERROR
                    )
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )

            return ServiceResult.s_Ok(upgraded, SettingsSchemaConstants.MSG_MIGRATED_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
