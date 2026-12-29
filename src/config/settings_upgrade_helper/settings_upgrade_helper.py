"""What several upgrade steps of the settings need."""

from collections.abc import Iterator, Mapping
from copy import deepcopy
from itertools import pairwise

from src.common import JsonNumber, NodeIdNormalizer
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_graph import GraphEdge


class SettingsUpgradeHelper:
    """Finds and compares saved values; a value that cannot be compared is not the old default."""

    @staticmethod
    def s_NodeEntries(
        raw_nodes: dict[str, object],
        node_id: str,
    ) -> Iterator[dict[str, object]]:
        """Yield the entries of one node, saved under its canonical or its DOM-style id."""
        try:
            for raw_id, entry in raw_nodes.items():
                if NodeIdNormalizer.s_Normalize(raw_id) == node_id and isinstance(entry, dict):
                    yield entry
        except Exception as exc:
            raise ValueError(f"Failed to find the entries of node '{node_id}'") from exc
        finally:
            pass

    @staticmethod
    def s_FindNodeParams(
        raw_nodes: dict[str, object],
        node_id: str,
    ) -> dict[str, object] | None:
        """Return the live params dict of a node entry, matching canonical or DOM-style ids."""
        try:
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, node_id):
                params = entry.get(SettingsJsonKeys.PARAMS)
                if isinstance(params, dict):
                    return params
            return None
        except Exception as exc:
            raise RuntimeError("Failed to find the node parameters") from exc
        finally:
            pass

    @staticmethod
    def s_ParamMatches(current: object, legacy: object) -> bool:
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
        except Exception as exc:
            raise RuntimeError("Failed to compare a parameter") from exc
        finally:
            pass

    @staticmethod
    def s_RefreshNodeParams(
        raw_nodes: dict[str, object],
        node_id: str,
        legacy: Mapping[str, object],
    ) -> bool:
        """Replace the untouched old defaults of a node by the new ones and add missing keys.

        True also when the node has no saved parameters, so there is nothing to do.
        """
        try:
            params = SettingsUpgradeHelper.s_FindNodeParams(raw_nodes, node_id)
            if params is None:
                return True
            current_defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS[node_id]
            matches = all(
                key in params and SettingsUpgradeHelper.s_ParamMatches(params[key], legacy_val)
                for key, legacy_val in legacy.items()
            )
            if matches:
                for key in legacy:
                    params[key] = current_defaults[key]
            for key, default_val in current_defaults.items():
                params.setdefault(key, deepcopy(default_val))
            return True
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the node parameters") from exc
        finally:
            pass

    @staticmethod
    def s_ReplaceUntouchedChain(
        raw_graph: object,
        old_nodes: tuple[str, ...],
        new_nodes: tuple[str, ...],
    ) -> bool:
        """Write the new chain when the saved graph still is exactly the old one.

        Both are wired in the order of their nodes.
        """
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
            edge_pairs = SettingsUpgradeHelper.c_EdgePairs(raw_graph.get(SettingsJsonKeys.EDGES))
            old_edges = tuple(pairwise(old_nodes))
            if not SettingsUpgradeHelper.c_IsSameChain(
                norm_active, edge_pairs, old_nodes, old_edges
            ):
                return False
            raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(new_nodes)
            raw_graph[SettingsJsonKeys.EDGES] = [
                GraphEdge(source, target).m_to_dict() for source, target in pairwise(new_nodes)
            ]
            return True
        except Exception as exc:
            raise RuntimeError("Failed to replace an untouched chain") from exc
        finally:
            pass

    @staticmethod
    def c_IsSameChain(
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
        except Exception as exc:
            raise RuntimeError("Failed to compare a saved chain") from exc
        finally:
            pass

    @staticmethod
    def c_EdgePairs(raw_edges: object) -> tuple[tuple[str, str], ...] | None:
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
        except Exception as exc:
            raise RuntimeError("Failed to read the saved wires") from exc
        finally:
            pass

    @staticmethod
    def s_IsCardAt(saved: object, place: tuple[float, float]) -> bool:
        """Return True when a saved card position is readable and still at place."""
        try:
            if not isinstance(saved, dict):
                return False
            saved_x = NumericClampHelper.s_ParseFloat(saved.get(SettingsJsonKeys.X))
            saved_y = NumericClampHelper.s_ParseFloat(saved.get(SettingsJsonKeys.Y))
            if saved_x is None or saved_y is None:
                return False
            place_x, place_y = place
            limit = SettingsSchemaConstants.COORD_MATCH_TOLERANCE
            return abs(saved_x - place_x) <= limit and abs(saved_y - place_y) <= limit
        except Exception as exc:
            raise RuntimeError("Failed to compare a card place") from exc
        finally:
            pass
