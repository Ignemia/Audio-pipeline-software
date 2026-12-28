"""Moves saved card places to the larger cards of settings schema 9."""

from itertools import combinations

from src.config.canvas_layout_arranger import CanvasLayoutArranger
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_graph import GraphJsonKeys


class CanvasLayoutUpgrader:
    """Upgrades the layout of a schema 8 document to schema 9."""

    @staticmethod
    def s_UpgradeV8ToV9(upgraded: dict[str, object]) -> bool:
        """Spread a saved layout for the larger cards; arrange it anew if it no longer fits."""
        try:
            layout = upgraded.get(SettingsJsonKeys.LAYOUT)
            saved = (
                layout.get(SettingsJsonKeys.NODE_POSITIONS) if isinstance(layout, dict) else None
            )
            if isinstance(layout, dict) and isinstance(saved, dict):
                chain = CanvasLayoutUpgrader.c_SignalOrder(upgraded.get(SettingsJsonKeys.GRAPH))
                places = CanvasLayoutUpgrader.c_Spread(saved)
                if not CanvasLayoutUpgrader.c_Fits(places, chain):
                    places.update(CanvasLayoutArranger.s_Arrange(chain))
                saved.update(places)
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = SettingsSchemaConstants.SCHEMA_V9
            return True
        except Exception:
            return False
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
            active = [to_dom_id(node) for node in raw_active or [] if isinstance(node, str)]
            targets = {
                to_dom_id(str(edge.get(GraphJsonKeys.SOURCE_ID))): to_dom_id(
                    str(edge.get(GraphJsonKeys.TARGET_ID))
                )
                for edge in raw_edges or []
                if isinstance(edge, dict)
            }
            order: list[str] = []
            node: str | None = next(iter(CanvasLayoutConstants.DEFAULT_NODE_POSITIONS))
            while node is not None and node in active and node not in order:
                order.append(node)
                node = targets.get(node)
            return [*order, *(other for other in active if other not in order)]
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def c_Spread(saved: dict[str, object]) -> dict[str, dict[str, float]]:
        """Return the readable places, moved apart as much as the cards grew."""
        try:
            layout = CanvasLayoutConstants
            places: dict[str, dict[str, float]] = {}
            for key, place in saved.items():
                if not isinstance(place, dict):
                    continue
                spread: dict[str, float] = {}
                for index, axis in enumerate((SettingsJsonKeys.X, SettingsJsonKeys.Y)):
                    value = NumericClampHelper.s_ParseFloat(place.get(axis))
                    if value is None:
                        break
                    ratio = layout.GRID_STEP[index] / layout.LEGACY_STEP[index]
                    offset = (value - layout.LEGACY_ORIGIN[index]) * ratio
                    spread[axis] = round(max(0.0, layout.GRID_PLACES[0][index] + offset), 1)
                else:
                    places[key] = spread
            return places
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def c_Fits(places: dict[str, dict[str, float]], chain: list[str]) -> bool:
        """Return True when the used cards are inside the default window and do not overlap."""
        try:
            layout = CanvasLayoutConstants
            to_dom_id = DefaultSettingsFactory.s_ToDomNodeId
            used = [
                (place[SettingsJsonKeys.X], place[SettingsJsonKeys.Y])
                for key, place in places.items()
                if to_dom_id(key) in chain
            ]
            is_inside = all(x + layout.CARD_WIDTH <= layout.FULL_WIDTH for x, _ in used)
            return is_inside and not any(
                abs(x1 - x2) < layout.CARD_WIDTH and abs(y1 - y2) < layout.CARD_HEIGHT
                for (x1, y1), (x2, y2) in combinations(used, 2)
            )
        except Exception:
            return False
        finally:
            pass
