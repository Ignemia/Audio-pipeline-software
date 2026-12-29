"""Moves saved card places to the larger cards of settings schema 9."""

from itertools import combinations
from typing import Any

from src.config.canvas_layout_arranger import CanvasLayoutArranger
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.dsp_graph import GraphConstants, GraphJsonKeys


class CanvasLayoutUpgrader(ISettingsUpgradeStep):
    """Upgrades the layout of a schema 8 document to schema 9."""

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Spread a saved layout for the larger cards; arrange it anew if it no longer fits."""
        try:
            layout = document.get(SettingsJsonKeys.LAYOUT)
            saved = (
                layout.get(SettingsJsonKeys.NODE_POSITIONS) if isinstance(layout, dict) else None
            )
            if isinstance(layout, dict) and isinstance(saved, dict):
                chain = CanvasLayoutUpgrader.c_SignalOrder(document.get(SettingsJsonKeys.GRAPH))
                places = CanvasLayoutUpgrader.c_Spread(saved)
                if not CanvasLayoutUpgrader.c_Fits(places, chain):
                    arranged = CanvasLayoutArranger.s_Arrange(chain)
                    CanvasLayoutUpgrader.c_DropRawAliases(places, arranged)
                    CanvasLayoutUpgrader.c_DropRawAliases(saved, arranged)
                    places.update(arranged)
                saved.update(places)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_DropRawAliases(
        target: dict[str, Any],
        arranged: dict[str, dict[str, float]],
    ) -> bool:
        """Remove raw node-id keys whose canonical DOM key is present in arranged."""
        try:
            to_dom_id = DefaultSettingsFactory.s_ToDomNodeId
            stale_keys = [
                key
                for key in list(target)
                if key != to_dom_id(key) and to_dom_id(key) in arranged
            ]
            for key in stale_keys:
                target.pop(key, None)
            return True
        except Exception as exc:
            raise RuntimeError("Failed to drop the doubled card places") from exc
        finally:
            pass

    @staticmethod
    def c_SignalOrder(graph: object) -> list[str]:
        """Return the active nodes as the wires connect them, starting at the microphone."""
        try:
            if not isinstance(graph, dict):
                return []
            to_dom_id = DefaultSettingsFactory.s_ToDomNodeId
            raw_active = graph.get(SettingsJsonKeys.ACTIVE_NODES)
            raw_edges = graph.get(SettingsJsonKeys.EDGES)
            if not isinstance(raw_active, list):
                raw_active = []
            if not isinstance(raw_edges, list):
                raw_edges = []
            active = [to_dom_id(node) for node in raw_active if isinstance(node, str)]
            targets = {
                to_dom_id(str(edge.get(GraphJsonKeys.SOURCE_ID))): to_dom_id(
                    str(edge.get(GraphJsonKeys.TARGET_ID))
                )
                for edge in raw_edges
                if isinstance(edge, dict)
            }
            order: list[str] = []
            node: str | None = to_dom_id(GraphConstants.INPUT_NODE_ID)
            while node is not None and node in active and node not in order:
                order.append(node)
                node = targets.get(node)
            return [*order, *(other for other in active if other not in order)]
        except Exception as exc:
            raise RuntimeError("Failed to read the signal order") from exc
        finally:
            pass

    @staticmethod
    def c_Spread(saved: dict[str, object]) -> dict[str, dict[str, float]]:
        """Return the readable places, moved apart as much as the cards grew."""
        try:
            step_x, step_y = CanvasLayoutConstants.GRID_STEP
            old_step_x, old_step_y = CanvasLayoutConstants.LEGACY_STEP
            old_origin_x, old_origin_y = CanvasLayoutConstants.LEGACY_ORIGIN
            origin_x, origin_y = next(iter(CanvasLayoutConstants.GRID_PLACES))  # first card
            places: dict[str, dict[str, float]] = {}
            for key, place in saved.items():
                if not isinstance(place, dict):
                    continue
                saved_x = NumericClampHelper.s_ParseFloat(place.get(SettingsJsonKeys.X))
                saved_y = NumericClampHelper.s_ParseFloat(place.get(SettingsJsonKeys.Y))
                if saved_x is None or saved_y is None:
                    continue
                places[key] = {
                    SettingsJsonKeys.X: CanvasLayoutUpgrader.c_SpreadAxis(
                        saved_x, old_origin_x, origin_x, step_x / old_step_x
                    ),
                    SettingsJsonKeys.Y: CanvasLayoutUpgrader.c_SpreadAxis(
                        saved_y, old_origin_y, origin_y, step_y / old_step_y
                    ),
                }
            return places
        except Exception as exc:
            raise RuntimeError("Failed to spread the card places") from exc
        finally:
            pass

    @staticmethod
    def c_SpreadAxis(value: float, old_origin: float, new_origin: float, ratio: float) -> float:
        """Return one coordinate, its distance from the first card grown by ratio."""
        try:
            spread = max(0.0, new_origin + (value - old_origin) * ratio)
            return round(spread, CanvasLayoutConstants.SPREAD_ROUND_DIGITS)
        except Exception as exc:
            raise ValueError("Failed to spread a card place") from exc
        finally:
            pass

    @staticmethod
    def c_Fits(places: dict[str, dict[str, float]], chain: list[str]) -> bool:
        """Return True when the used cards are inside the default window and do not overlap."""
        try:
            to_dom_id = DefaultSettingsFactory.s_ToDomNodeId
            used = [
                (place[SettingsJsonKeys.X], place[SettingsJsonKeys.Y])
                for key, place in places.items()
                if not chain or to_dom_id(key) in chain
            ]
            is_inside = all(
                pos_x + CanvasLayoutConstants.CARD_WIDTH <= CanvasLayoutConstants.FULL_WIDTH
                for pos_x, _ in used
            )
            return is_inside and not any(
                abs(first_x - second_x) < CanvasLayoutConstants.CARD_WIDTH
                and abs(first_y - second_y) < CanvasLayoutConstants.CARD_HEIGHT
                for (first_x, first_y), (second_x, second_y) in combinations(used, 2)
            )
        except Exception as exc:
            raise RuntimeError("Failed to check the card places") from exc
        finally:
            pass
