"""Places node cards on the canvas."""

from src.common import NodeIdNormalizer
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.settings_json_keys import SettingsJsonKeys


class CanvasLayoutArranger:
    """Places node cards on the grid of the canvas."""

    @staticmethod
    def s_Arrange(chain: list[str]) -> dict[str, dict[str, float]]:
        """Place the chain along the grid in signal order, then the unused nodes."""
        try:
            known = [
                NodeIdNormalizer.s_ToDomNodeId(node_id)
                for node_id in CanvasLayoutConstants.DEFAULT_NODE_POSITIONS
            ]
            used: list[str] = []
            for node_id in chain:
                dom = NodeIdNormalizer.s_ToDomNodeId(node_id)
                if dom in known and dom not in used:
                    used.append(dom)
            unused = [dom for dom in known if dom not in used]
            return {
                dom: {SettingsJsonKeys.X: x, SettingsJsonKeys.Y: y}
                for dom, (x, y) in zip(
                    [*used, *unused], CanvasLayoutConstants.GRID_PLACES, strict=False
                )
            }
        except Exception as exc:
            raise RuntimeError("Failed to arrange the cards") from exc
        finally:
            pass
