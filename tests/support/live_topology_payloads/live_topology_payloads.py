"""Valid and cyclic edge payload builders for live graph command tests."""

from src.dsp_graph import GraphConstants
from tests.support.live_update_test_constants import LiveUpdateTestConstants


class LiveTopologyPayloads:
    """Valid and cyclic edge sets used to rewire the graph while audio flows."""

    @classmethod
    def c_Edge(cls, source: str, target: str) -> dict[str, str]:
        """Build wire-format edge dictionary connecting ``source`` to ``target``."""
        try:
            return {
                LiveUpdateTestConstants.FROM_KEY: source,
                LiveUpdateTestConstants.TO_KEY: target,
                LiveUpdateTestConstants.TO_PIN_KEY: LiveUpdateTestConstants.PIN_IN,
            }
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Chain(cls, middle_node: str, middle_id: str) -> dict[str, object]:
        """Build 3-node input -> middle -> output topology payload."""
        try:
            return {
                LiveUpdateTestConstants.ACTIVE_NODES_KEY: [
                    GraphConstants.INPUT_NODE_ID,
                    middle_id,
                    GraphConstants.OUTPUT_NODE_ID,
                ],
                LiveUpdateTestConstants.EDGES_KEY: [
                    cls.c_Edge(LiveUpdateTestConstants.INPUT_NODE, middle_node),
                    cls.c_Edge(middle_node, LiveUpdateTestConstants.OUTPUT_NODE),
                ],
            }
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_AecChain(cls) -> dict[str, object]:
        """Return input -> aec -> output topology payload."""
        try:
            return cls.c_Chain(LiveUpdateTestConstants.AEC_NODE, LiveUpdateTestConstants.AEC_ID)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_GateChain(cls) -> dict[str, object]:
        """Return input -> gate -> output topology payload."""
        try:
            return cls.c_Chain(
                LiveUpdateTestConstants.GATE_NODE, LiveUpdateTestConstants.GATE_ID
            )
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Cyclic(cls) -> dict[str, object]:
        """Return invalid cyclic gate <-> aec graph payload."""
        try:
            return {
                LiveUpdateTestConstants.EDGES_KEY: [
                    cls.c_Edge(
                        LiveUpdateTestConstants.GATE_NODE, LiveUpdateTestConstants.AEC_NODE
                    ),
                    cls.c_Edge(
                        LiveUpdateTestConstants.AEC_NODE, LiveUpdateTestConstants.GATE_NODE
                    ),
                ],
            }
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Audition(cls, node_ids: list[str]) -> dict[str, object]:
        """Return audition endpoint payload selecting ``node_ids``."""
        try:
            return {LiveUpdateTestConstants.SELECTED_IDS_KEY: node_ids}
        except Exception:
            raise
        finally:
            pass
