"""The check that no node fails unnoticed sees a node that hands its input back."""

import numpy as np
import pytest

from tests.support.failing_node import FailingNode
from tests.support.node_fault_watch import NodeFaultWatch


class TestNodeFaultWatch:
    """Without this record a node that never works looks like a clean passthrough."""

    @pytest.mark.expects_node_faults
    def test_a_failing_node_is_recorded(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every failed block is kept with its place, and the node still counts it."""
        try:
            watch = NodeFaultWatch()
            watch.m_install(monkeypatch)
            node = FailingNode(message="broken on purpose")
            block = np.full(16, 0.5, dtype=np.float32)
            np.testing.assert_array_equal(node.m_process(block), block)
            assert node.m_get_fault_state().m_get_total_failures() == 1
            assert len(watch.m_get_failures()) == 1
            assert "broken on purpose" in watch.m_get_failures()[0]
            assert "failing_node.py" in watch.m_get_failures()[0]
        except Exception:
            raise
        finally:
            pass

    def test_a_working_node_leaves_no_record(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A repaired node is not reported."""
        try:
            watch = NodeFaultWatch()
            watch.m_install(monkeypatch)
            node = FailingNode()
            node.m_broken = False
            node.m_process(np.zeros(16, dtype=np.float32))
            assert watch.m_get_failures() == []
        except Exception:
            raise
        finally:
            pass
