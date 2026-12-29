"""Helper functions for SettingsSchemaMigrator version-by-version upgrades."""

from copy import deepcopy
from itertools import pairwise

from src.common import JsonNumber, NodeIdNormalizer
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import NodeIds
from src.dsp_graph import GraphEdge
from src.dsp_inference import InferenceDeviceKey
from src.dsp_math import CurveType
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineId,
    DenoiseParameterConfig,
    DenoiseParamKeys,
)
from src.dsp_nodes.eq import EqConstants, EqParamKeys, EqPresetCatalog


def Config_Upgrade_V0_Flat_Keys(upgraded: dict[str, object]) -> bool:
    """Move v0 flat keys into the global section and add the other sections."""
    try:
        global_sec = upgraded.get(SettingsJsonKeys.GLOBAL)
        if not isinstance(global_sec, dict):
            global_sec = {}
            upgraded[SettingsJsonKeys.GLOBAL] = global_sec
        for flat_key in (
            SettingsJsonKeys.APP_MODE,
            SettingsJsonKeys.ACTIVE_OVERARCHING,
            SettingsJsonKeys.HARDWARE_TIER,
            SettingsJsonKeys.BUFFER_SIZE,
            SettingsJsonKeys.BUFFER_ALIAS,
            SettingsJsonKeys.MIC_ALIAS,
            SettingsJsonKeys.INPUT_DEVICE_NAME,
        ):
            if flat_key in upgraded and flat_key not in global_sec:
                global_sec[flat_key] = upgraded.pop(flat_key)

        upgraded.setdefault(SettingsJsonKeys.NODES, {})
        upgraded.setdefault(SettingsJsonKeys.GRAPH, {})
        upgraded.setdefault(SettingsJsonKeys.LAYOUT, {})
        upgraded.setdefault(SettingsJsonKeys.UI, {})
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Upgrade_V7_Eq_Preset(raw_nodes: dict[str, object]) -> bool:
    """Old preset names mean other curves now, so they become Custom.

    "flat" keeps its name while the saved curve really is flat.
    """
    try:
        for raw_id, entry in raw_nodes.items():
            if NodeIdNormalizer.s_Normalize(raw_id) != NodeIds.EQ or not isinstance(entry, dict):
                continue
            params = entry.get(SettingsJsonKeys.PARAMS)
            gains = None
            legacy_name = None
            if isinstance(params, dict):
                gains = params.get(EqParamKeys.GAINS)
                legacy_name = params.pop(SettingsJsonKeys.ACTIVE_PRESET_LEGACY, None)
            name = entry.get(SettingsJsonKeys.ACTIVE_PRESET) or legacy_name
            still_flat = (
                name == EqPresetCatalog.FLAT_ID
                and isinstance(gains, list)
                and bool(gains)
                and all(JsonNumber.s_Float(gain) == 0 for gain in gains)
            )
            if name is not None:
                entry[SettingsJsonKeys.ACTIVE_PRESET] = name if still_flat else None
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Matches_Topology(
    norm_active: tuple[str, ...],
    edge_pairs: tuple[tuple[str, str], ...] | None,
    expected_nodes: tuple[str, ...],
    expected_edges: tuple[tuple[str, str], ...],
) -> bool:
    """Return True when active nodes and edges match expected sets regardless of order."""
    try:
        if edge_pairs is None:
            return False
        return (
            len(norm_active) == len(expected_nodes)
            and frozenset(norm_active) == frozenset(expected_nodes)
            and len(edge_pairs) == len(expected_edges)
            and frozenset(edge_pairs) == frozenset(expected_edges)
        )
    except Exception:
        return False
    finally:
        pass


def Config_Replace_Untouched_Chain(
    raw_graph: object,
    old_nodes: tuple[str, ...],
    old_edges: tuple[tuple[str, str], ...],
    new_nodes: tuple[str, ...],
    new_edges: tuple[tuple[str, str], ...],
) -> bool:
    """Write the new nodes and wires when the saved graph still is exactly the old chain."""
    try:
        if not isinstance(raw_graph, dict):
            return False
        raw_active = raw_graph.get(SettingsJsonKeys.ACTIVE_NODES)
        if not isinstance(raw_active, list):
            return False
        norm_active = tuple(
            NodeIdNormalizer.s_Normalize(nid)
            for nid in raw_active
            if isinstance(nid, str) and nid.strip()
        )
        edge_pairs = Config_Extract_Edge_Pairs(raw_graph.get(SettingsJsonKeys.EDGES))
        if not Config_Matches_Topology(norm_active, edge_pairs, old_nodes, old_edges):
            return False
        raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(new_nodes)
        raw_graph[SettingsJsonKeys.EDGES] = [
            GraphEdge(source, target).m_to_dict() for source, target in new_edges
        ]
        return True
    except Exception as exc:
        raise RuntimeError("Failed to replace an untouched chain") from exc
    finally:
        pass


def Config_Extract_Edge_Pairs(raw_edges: object) -> tuple[tuple[str, str], ...] | None:
    """Normalize raw JSON edge list into canonical (src, dst) tuples."""
    try:
        from src.api import GraphEdgeParser

        if not isinstance(raw_edges, list):
            return None
        pairs: list[tuple[str, str]] = []
        for item in raw_edges:
            if not isinstance(item, dict):
                return None
            edge_res = GraphEdgeParser.s_Parse(item)
            edge_obj = edge_res.m_get_data()
            if edge_res.m_is_err() or edge_obj is None:
                return None
            pairs.append((edge_obj.m_get_source_id(), edge_obj.m_get_target_id()))
        return tuple(pairs)
    except Exception:
        return None
    finally:
        pass


def Config_Matches_Legacy_V1_Positions(
    raw_positions: dict[str, object],
    expected_positions: dict[str, tuple[float, float]],
) -> bool:
    """Return True if every stored coordinate matches untouched legacy v1 defaults."""
    try:
        if not raw_positions:
            return False
        for raw_key, pos_val in raw_positions.items():
            dom_key = DefaultSettingsFactory.s_ToDomNodeId(raw_key)
            expected = expected_positions.get(dom_key)
            if expected is None or not isinstance(pos_val, dict):
                return False
            px = NumericClampHelper.s_ParseFloat(pos_val.get(SettingsJsonKeys.X))
            py = NumericClampHelper.s_ParseFloat(pos_val.get(SettingsJsonKeys.Y))
            if px is None or py is None:
                return False
            expected_x, expected_y = expected
            limit = SettingsSchemaConstants.COORD_MATCH_TOLERANCE
            if abs(px - expected_x) > limit or abs(py - expected_y) > limit:
                return False
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Matches_V2_Gate_Aec_Coords(
    raw_positions: dict[str, object],
    v2_positions: dict[str, tuple[float, float]],
) -> bool:
    """Return True when node-gate and node-aec still sit at untouched V2 coordinates."""
    try:
        gate_dom = DefaultSettingsFactory.s_ToDomNodeId(NodeIds.GATE)
        aec_dom = DefaultSettingsFactory.s_ToDomNodeId(NodeIds.AEC)
        pos_gate = raw_positions.get(gate_dom)
        pos_aec = raw_positions.get(aec_dom)
        if not isinstance(pos_gate, dict) or not isinstance(pos_aec, dict):
            return False
        gx = NumericClampHelper.s_ParseFloat(pos_gate.get(SettingsJsonKeys.X))
        gy = NumericClampHelper.s_ParseFloat(pos_gate.get(SettingsJsonKeys.Y))
        ax = NumericClampHelper.s_ParseFloat(pos_aec.get(SettingsJsonKeys.X))
        ay = NumericClampHelper.s_ParseFloat(pos_aec.get(SettingsJsonKeys.Y))
        if gx is None or gy is None or ax is None or ay is None:
            return False
        gate_x, gate_y = v2_positions[gate_dom]
        aec_x, aec_y = v2_positions[aec_dom]
        limit = SettingsSchemaConstants.COORD_MATCH_TOLERANCE
        return (
            abs(gx - gate_x) <= limit
            and abs(gy - gate_y) <= limit
            and abs(ax - aec_x) <= limit
            and abs(ay - aec_y) <= limit
        )
    except Exception:
        return False
    finally:
        pass


def Config_Upgrade_V2_Gate_Params(
    raw_nodes: dict[str, object],
    legacy_gate_params: dict[str, float],
) -> bool:
    """Backfill V3 gate keys and upgrade untouched V2 factory gate defaults."""
    try:
        gate_entry = raw_nodes.get(NodeIds.GATE)
        if not isinstance(gate_entry, dict):
            return False
        gate_params = gate_entry.get(SettingsJsonKeys.PARAMS)
        if not isinstance(gate_params, dict):
            return False
        current_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS[
            NodeIds.GATE
        ]
        matches_v2_factory = True
        limit = SettingsSchemaConstants.PARAM_MATCH_TOLERANCE
        for key, legacy_val in legacy_gate_params.items():
            cur_val = NumericClampHelper.s_ParseFloat(gate_params.get(key))
            if cur_val is None or abs(cur_val - legacy_val) > limit:
                matches_v2_factory = False
                break
        if matches_v2_factory:
            for key in legacy_gate_params:
                gate_params[key] = current_defaults[key]
        for key, default_val in current_defaults.items():
            gate_params.setdefault(key, default_val)
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Param_Value_Matches(current: object, legacy: object) -> bool:
    """Return True when a stored value equals a legacy factory value (strict on type)."""
    try:
        if isinstance(legacy, bool):
            return isinstance(current, bool) and current is legacy
        if isinstance(legacy, str):
            return isinstance(current, str) and current == legacy
        legacy_num = NumericClampHelper.s_ParseFloat(legacy)
        current_num = JsonNumber.s_Float(current)
        if legacy_num is None or current_num is None:
            return False
        return abs(current_num - legacy_num) <= SettingsSchemaConstants.PARAM_MATCH_TOLERANCE
    except Exception:
        return False
    finally:
        pass


def Config_Find_Node_Params(
    raw_nodes: dict[str, object],
    node_id: str,
) -> dict[str, object] | None:
    """Return the live params dict of a node entry, matching canonical or DOM-style ids."""
    try:
        for raw_id, entry in raw_nodes.items():
            if NodeIdNormalizer.s_Normalize(raw_id) != node_id or not isinstance(entry, dict):
                continue
            params = entry.get(SettingsJsonKeys.PARAMS)
            if isinstance(params, dict):
                return params
        return None
    except Exception:
        return None
    finally:
        pass


def Config_Upgrade_V3_Node_Params(
    raw_nodes: dict[str, object],
    node_id: str,
    legacy: dict[str, object],
) -> bool:
    """Refresh untouched V3 factory params to V4 defaults and backfill new keys."""
    try:
        params = Config_Find_Node_Params(raw_nodes, node_id)
        if params is None:
            return False
        current_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS[node_id]
        matches = all(
            key in params and Config_Param_Value_Matches(params[key], legacy_val)
            for key, legacy_val in legacy.items()
        )
        if matches:
            for key in legacy:
                params[key] = current_defaults[key]
        for key, default_val in current_defaults.items():
            params.setdefault(key, deepcopy(default_val))
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Upgrade_V4_Denoise(raw_nodes: dict[str, object]) -> bool:
    """Old engines become Automatic, "Off" disables the node, the strength is kept and clamped."""
    try:
        config = DenoiseParameterConfig()
        for raw_id, entry in raw_nodes.items():
            if NodeIdNormalizer.s_Normalize(raw_id) != NodeIds.DENOISE or not isinstance(
                entry, dict
            ):
                continue
            old = entry.get(SettingsJsonKeys.PARAMS)
            old = old if isinstance(old, dict) else {}
            params = config.m_get_defaults()
            if old.get(DenoiseParamKeys.MODEL) == DenoiseConstants.LEGACY_OFF_MODEL:
                entry[SettingsJsonKeys.ENABLED] = False
            limit = JsonNumber.s_Float(old.get(DenoiseParamKeys.LIMIT))
            if limit is not None:
                clamped = NumericClampHelper.s_ClampFloat(
                    limit, DenoiseConstants.MIN_LIMIT_DB, DenoiseConstants.MAX_LIMIT_DB
                )
                config.m_commit(DenoiseParamKeys.LIMIT, clamped, params)
            entry[SettingsJsonKeys.PARAMS] = params
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Upgrade_V5_Denoise(raw_nodes: dict[str, object]) -> bool:
    """The card number becomes a device: Inworld keeps a graphics card, the rest is Automatic.

    DPDFNet, which used to run on the card, now runs on the processor.
    """
    try:
        for raw_id, entry in raw_nodes.items():
            if NodeIdNormalizer.s_Normalize(raw_id) != NodeIds.DENOISE or not isinstance(
                entry, dict
            ):
                continue
            params = entry.get(SettingsJsonKeys.PARAMS)
            if not isinstance(params, dict):
                continue
            params.pop(DenoiseConstants.LEGACY_ADAPTER_KEY, None)
            on_card = params.get(DenoiseParamKeys.MODEL) == DenoiseEngineId.INWORLD.value
            device = InferenceDeviceKey.ANY_CARD.value if on_card else InferenceDeviceKey.AUTO.value
            params.setdefault(DenoiseParamKeys.DEVICE, device)
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Spread_Eq_Frequencies(saved: object) -> list[object] | None:
    """Return saved bands at least the node's minimum apart; None when they need no change."""
    try:
        if not isinstance(saved, list) or len(saved) < 2:
            return None
        if any(JsonNumber.s_Float(band) is None for band in saved):
            return None
        bands = [float(band) for band in saved]
        gap = SettingsSchemaConstants.EQ_MIN_BAND_GAP_HZ
        digits = SettingsSchemaConstants.EQ_BAND_DIGITS
        floor_hz = EqConstants.MIN_FREQUENCY_HZ
        if all(high - low >= gap for low, high in pairwise(bands)) and bands[0] >= floor_hz:
            return None
        bands[0] = round(max(bands[0], floor_hz), digits)
        for band_index in range(1, len(bands)):
            bands[band_index] = round(max(bands[band_index], bands[band_index - 1] + gap), digits)
        ceiling = SettingsSchemaConstants.EQ_MAX_BAND_HZ
        for band_index in reversed(range(len(bands))):
            bands[band_index] = round(min(bands[band_index], ceiling), digits)
            ceiling = bands[band_index] - gap
        if bands[0] < floor_hz:
            return None
        return list(bands)
    except Exception:
        return None
    finally:
        pass


def Config_Flatten_Old_Eq_Default(
    raw_nodes: dict[str, object],
    params: dict[str, object],
    legacy_gains: tuple[float, ...],
) -> bool:
    """Make the old default curve flat; True when it was still the untouched default.

    A chosen preset counts as a choice, even when it has the old default gains.
    """
    try:
        has_chosen_preset = bool(params.get(SettingsJsonKeys.ACTIVE_PRESET_LEGACY)) or any(
            isinstance(entry, dict)
            and entry.get(SettingsJsonKeys.PARAMS) is params
            and entry.get(SettingsJsonKeys.ACTIVE_PRESET)
            for entry in raw_nodes.values()
        )
        gains = params.get(EqParamKeys.GAINS)
        if has_chosen_preset or not isinstance(gains, list) or len(gains) != len(legacy_gains):
            return False
        if not all(
            Config_Param_Value_Matches(value, legacy)
            for value, legacy in zip(gains, legacy_gains, strict=True)
        ):
            return False
        params[EqParamKeys.GAINS] = [0.0] * len(gains)
        params[EqParamKeys.CURVE_TYPE] = CurveType.PCHIP.value
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Add_Eq_Slope_Lists(params: dict[str, object], band_count: int) -> bool:
    """Give a curve without slopes one automatic slope per band; saved slopes stay."""
    try:
        params.setdefault(EqParamKeys.SLOPES, [0.0] * band_count)
        params.setdefault(EqParamKeys.SLOPE_MANUAL, [0] * band_count)
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Upgrade_V6_Eq(
    raw_nodes: dict[str, object],
    legacy_gains: tuple[float, ...],
) -> bool:
    """Flatten the old default, move crowded bands apart and add the slope lists.

    Settings without a list of gains stay as they are.
    """
    try:
        params = Config_Find_Node_Params(raw_nodes, NodeIds.EQ)
        if params is None:
            return False
        gains = params.get(EqParamKeys.GAINS)
        if not isinstance(gains, list):
            return False
        Config_Flatten_Old_Eq_Default(raw_nodes, params, legacy_gains)
        spread = Config_Spread_Eq_Frequencies(params.get(EqParamKeys.FREQUENCIES))
        if spread is not None:
            params[EqParamKeys.FREQUENCIES] = spread
        return Config_Add_Eq_Slope_Lists(params, len(gains))
    except Exception:
        return False
    finally:
        pass
