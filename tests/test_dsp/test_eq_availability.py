"""M14: the eq node is offered as implemented and reports its response over the API layer."""

from typing import Any

from src.api.graph_controller.utils import Api_Serialize_Node_State
from src.dsp_core import NodeIds, NodeImplementationStatus
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.eq_probe import EqProbe


class TestEqAvailability:
    """Unit checks; no server is started."""

    def test_catalog_offers_the_equalizer(self) -> None:
        """The catalog builds an implemented EqNode."""
        try:
            entry = next(
                e for e in DefaultNodeCatalog.s_Entries() if e.m_meta.m_node_id == NodeIds.EQ
            )
            assert entry.m_meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            assert entry.m_node_class is type(EqProbe.c_Node())
        except Exception:
            raise
        finally:
            pass

    def test_node_state_carries_the_response(self) -> None:
        """8.6: equal-length lists and no removed region when flat."""
        try:
            state: Any = Api_Serialize_Node_State(EqProbe.c_Node())
            report = state["response"]
            count = len(report["freqs_hz"])
            assert count >= 100
            assert len(report["target_db"]) == len(report["response_db"]) == count
            assert report["removed"] == []
        except Exception:
            raise
        finally:
            pass

    def test_other_nodes_have_no_response(self) -> None:
        """Only response-curve nodes add the field."""
        try:
            node = PassthroughAudioNode("denoise", "AI Denoise")
            assert "response" not in Api_Serialize_Node_State(node)
        except Exception:
            raise
        finally:
            pass
