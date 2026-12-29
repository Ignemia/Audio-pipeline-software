"""Settings schema 9: saved card places move apart for the larger cards."""

from itertools import combinations
from typing import Any

from src.common import NodeIdNormalizer
from src.config import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
)
from src.config.canvas_layout_arranger import CanvasLayoutArranger
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.canvas_layout_upgrader import CanvasLayoutUpgrader

CHAIN = ["input", "gate", "comp", "output"]


class TestCanvasLayoutUpgrade:
    """No card may overlap another one or leave the default window after the upgrade."""

    @staticmethod
    def c_Upgraded(chain: list[str], places: dict[str, Any]) -> Any:
        """The node places of a schema 8 document after the upgrade."""
        try:
            document: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            document[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V8
            graph = document[SettingsJsonKeys.GRAPH]
            graph[SettingsJsonKeys.ACTIVE_NODES] = sorted(chain)
            graph[SettingsJsonKeys.EDGES] = [
                {"source_id": source, "target_id": target, "target_port": "main"}
                for source, target in zip(chain, chain[1:], strict=False)
            ]
            document[SettingsJsonKeys.LAYOUT][SettingsJsonKeys.NODE_POSITIONS] = places
            result = SettingsSchemaMigrator.s_Migrate(document)
            assert result.m_is_ok()
            data: Any = result.m_get_data()
            version = data[SettingsJsonKeys.SCHEMA_VERSION]
            assert version == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            return data[SettingsJsonKeys.LAYOUT][SettingsJsonKeys.NODE_POSITIONS]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Place(index: int) -> dict[str, float]:
        """One place of the grid."""
        try:
            x, y = CanvasLayoutConstants.GRID_PLACES[index]
            return {"x": x, "y": y}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_HasOverlap(places: dict[str, Any]) -> bool:
        """True when two cards are closer than one card is wide and high."""
        try:
            layout = CanvasLayoutConstants
            return any(
                abs(first["x"] - other["x"]) < layout.CARD_WIDTH
                and abs(first["y"] - other["y"]) < layout.CARD_HEIGHT
                for first, other in combinations(places.values(), 2)
            )
        except Exception:
            raise
        finally:
            pass

    def test_own_layout_keeps_its_shape(self) -> None:
        """Cards that still fit are only moved apart."""
        try:
            places = self.c_Upgraded(
                CHAIN,
                {
                    "node-input": {"x": 40, "y": 70},
                    "node-gate": {"x": 270, "y": 70},
                    "node-comp": {"x": 270, "y": 235},
                    "node-output": {"x": 40, "y": 400},
                },
            )
            assert places == {
                "node-input": {"x": 57.0, "y": 40.0},
                "node-gate": {"x": 340.0, "y": 40.0},
                "node-comp": {"x": 340.0, "y": 234.0},
                "node-output": {"x": 57.0, "y": 428.0},
            }
        except Exception:
            raise
        finally:
            pass

    def test_too_wide_layout_follows_the_wires(self) -> None:
        """Five old columns do not fit; the cards go on the grid in signal order."""
        try:
            places = self.c_Upgraded(
                CHAIN,
                {
                    "node-output": {"x": 40, "y": 70},
                    "node-comp": {"x": 500, "y": 70},
                    "node-gate": {"x": 730, "y": 70},
                    "node-input": {"x": 960, "y": 70},
                },
            )
            for index, node_id in enumerate(CHAIN):
                assert places[f"node-{node_id}"] == self.c_Place(index)
        except Exception:
            raise
        finally:
            pass

    def test_overlapping_cards_are_separated(self) -> None:
        """Cards on top of each other are arranged anew."""
        try:
            stacked = {f"node-{node_id}": {"x": 50, "y": 80} for node_id in CHAIN}
            places = self.c_Upgraded(CHAIN, stacked)
            assert set(places) >= {f"node-{node_id}" for node_id in CHAIN}
            assert not self.c_HasOverlap(places)
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_places_do_not_stop_the_upgrade(self) -> None:
        """A broken place stays as it is; the loader handles it later."""
        try:
            places = self.c_Upgraded(["input"], {"node-input": "nowhere"})
            assert places == {"node-input": "nowhere"}
        except Exception:
            raise
        finally:
            pass

    def test_one_unreadable_number_keeps_the_rest_of_the_layout(self) -> None:
        """A card with a broken number stays as it is; the good cards are only moved apart."""
        try:
            broken = {"x": "wide", "y": 70}
            places = self.c_Upgraded(
                CHAIN,
                {
                    "node-input": {"x": 40, "y": 70},
                    "node-gate": {"x": 270, "y": 70},
                    "node-comp": broken,
                    "node-output": {"x": 40, "y": 400},
                },
            )
            assert places["node-comp"] == broken
            assert places["node-input"] == {"x": 57.0, "y": 40.0}
            assert places["node-gate"] == {"x": 340.0, "y": 40.0}
            assert places["node-output"] == {"x": 57.0, "y": 428.0}
        except Exception:
            raise
        finally:
            pass

    def test_unused_nodes_follow_the_chain(self) -> None:
        """Every node has its own place, whatever the chain is."""
        try:
            places = CanvasLayoutArranger.s_Arrange(["input", "denoise", "output"])
            assert places["node-denoise"] == self.c_Place(1)
            assert len(places) == len(CanvasLayoutConstants.DEFAULT_NODE_POSITIONS)
            assert len({(p["x"], p["y"]) for p in places.values()}) == len(places)
        except Exception:
            raise
        finally:
            pass

    def test_default_chain_uses_the_default_places(self) -> None:
        """The arranger and the defaults describe the same picture."""
        try:
            chain = DefaultSettingsFactory.s_CreateDefaultActiveNodes()
            places = CanvasLayoutArranger.s_Arrange(chain)
            assert {
                dom: (place["x"], place["y"]) for dom, place in places.items()
            } == {
                NodeIdNormalizer.s_ToDomNodeId(node_id): place
                for node_id, place in CanvasLayoutConstants.DEFAULT_NODE_POSITIONS.items()
            }
            assert not self.c_HasOverlap(places)
            for place in places.values():
                right_edge = place["x"] + CanvasLayoutConstants.CARD_WIDTH
                assert right_edge <= CanvasLayoutConstants.FULL_WIDTH
                assert place["y"] >= 0
        except Exception:
            raise
        finally:
            pass

    def test_partial_v8_without_graph_rearranges_overlapping_or_overflowing_cards(self) -> None:
        """Without a graph section, c_Fits checks every saved card instead of passing vacuously."""
        try:
            document: dict[str, Any] = {
                SettingsJsonKeys.SCHEMA_VERSION: SettingsSchemaConstants.SCHEMA_V8,
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: {
                        "node-input": {"x": 50, "y": 80},
                        "node-output": {"x": 50, "y": 80},
                    }
                },
            }
            result = SettingsSchemaMigrator.s_Migrate(document)
            assert result.m_is_ok()
            migrated = result.m_get_data()
            assert isinstance(migrated, dict)
            layout = migrated[SettingsJsonKeys.LAYOUT]
            assert isinstance(layout, dict)
            places = layout[SettingsJsonKeys.NODE_POSITIONS]
            assert isinstance(places, dict)
            assert not self.c_HasOverlap(places)
            for place in places.values():
                right_edge = place["x"] + CanvasLayoutConstants.CARD_WIDTH
                assert right_edge <= CanvasLayoutConstants.FULL_WIDTH
        except Exception:
            raise
        finally:
            pass

    def test_raw_node_keys_are_removed_when_layout_is_rearranged(self) -> None:
        """Rearrangement emits canonical DOM keys and drops raw-key duplicates like 'input'."""
        try:
            stacked_raw = {node_id: {"x": 50, "y": 80} for node_id in CHAIN}
            places = self.c_Upgraded(CHAIN, stacked_raw)
            for node_id in CHAIN:
                assert node_id not in places
                assert f"node-{node_id}" in places
            assert not self.c_HasOverlap(places)
        except Exception:
            raise
        finally:
            pass

    def test_arranger_deduplicates_and_filters_unknown_nodes(self) -> None:
        """Duplicate or unknown node IDs never consume extra grid slots or shift known nodes."""
        try:
            places = CanvasLayoutArranger.s_Arrange(
                ["input", "gate", "gate", "node-gate", "unknown_node", "output"]
            )
            assert "node-unknown_node" not in places
            assert len(places) == len(CanvasLayoutConstants.DEFAULT_NODE_POSITIONS)
            assert places["node-input"] == self.c_Place(0)
            assert places["node-gate"] == self.c_Place(1)
            assert places["node-output"] == self.c_Place(2)
            assert not self.c_HasOverlap(places)
        except Exception:
            raise
        finally:
            pass

    def test_signal_order_guards_non_list_fields_and_anchors_at_input(self) -> None:
        """Non-list active_nodes or edges degrade safely instead of iterating characters."""
        try:
            assert CanvasLayoutUpgrader.c_SignalOrder({"active_nodes": "gate", "edges": 123}) == []
            ordered = CanvasLayoutUpgrader.c_SignalOrder(
                {
                    "active_nodes": ["output", "gate", "input"],
                    "edges": [
                        {"source_id": "input", "target_id": "gate"},
                        {"source_id": "gate", "target_id": "output"},
                    ],
                }
            )
            assert ordered == ["node-input", "node-gate", "node-output"]
        except Exception:
            raise
        finally:
            pass
