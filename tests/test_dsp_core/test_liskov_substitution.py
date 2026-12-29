"""Liskov substitution battery across every registered AudioNode."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.dsp_core import AudioNode
from tests.support.registry_test_constants import RegistryTestConstants

NODE_IDS = [meta.m_node_id for meta in DefaultPipelineCatalog.s_BuildRegistry().m_list_meta()]


class TestLiskovSubstitution:
    """Every registered node survives the same generic battery."""

    @staticmethod
    def c_ProcessCleanly(node: AudioNode) -> bool:
        """Silence and a clipping block keep shape, stay finite and raise no fault."""
        try:
            silence = np.zeros(RegistryTestConstants.BLOCK, dtype=np.float32)
            clipping = np.full(RegistryTestConstants.BLOCK, 1.0, dtype=np.float32)
            for buf in (silence, clipping):
                out = node.m_process(buf.copy())
                assert out.shape == buf.shape and np.isfinite(out).all()
            # A node that raises is contained and passed through, so ask for its faults.
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", NODE_IDS)
    def test_node_runs_generic_battery(self, node_id: str) -> None:
        """Verify a catalog node implements the AudioNode contract substitutably."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            meta = next((m for m in registry.m_list_meta() if m.m_node_id == node_id), None)
            node = registry.m_create(node_id, RegistryTestConstants.RATE).m_get_data()
            assert meta is not None and node is not None
            assert node.m_get_node_id() == node_id
            assert node.m_get_implementation_status() == meta.m_implementation_status
            assert self.c_ProcessCleanly(node)
            assert node.m_set_sample_rate(RegistryTestConstants.LOW_RATE).m_is_ok()
            assert self.c_ProcessCleanly(node)
            assert node.m_reset() is True
            clone = node.m_create_audition_clone()
            assert isinstance(clone, AudioNode) and clone.m_get_node_id() == node_id
            assert clone.m_sync_from(node) is True
            assert self.c_ProcessCleanly(clone)
            assert isinstance(node.m_get_telemetry().m_to_dict(), dict)
        except Exception:
            raise
        finally:
            pass
