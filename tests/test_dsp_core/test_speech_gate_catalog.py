"""Catalog / registry wiring for speech_gate (placement per user decision D9)."""

from src.dsp_core import NodeImplementationStatus
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateCatalog:
    """Registered, implemented, placed after aec and gate (default chain or optional insert)."""

    def test_registered_implemented_and_default_location_after_aec_and_gate(self) -> None:
        """If in the default chain it sits right after gate (which follows aec); else optional."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            by_id = {e.m_meta.m_node_id: e.m_meta for e in DefaultNodeCatalog.s_Entries()}
            meta = by_id["speech_gate"]
            assert meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            chain = sorted(
                (m for m in by_id.values() if m.m_default_order is not None),
                key=lambda m: m.m_default_order or 0,
            )
            ids = [m.m_node_id for m in chain]
            if meta.m_default_order is None:
                assert meta.m_optional is True
            else:
                assert ids.index("aec") < ids.index("gate") < ids.index("speech_gate")
                assert ids.index("speech_gate") == ids.index("gate") + 1
            assert ids[0] == "input" and ids[-1] == "output"
        except Exception:
            raise
        finally:
            pass
