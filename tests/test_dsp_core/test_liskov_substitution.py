"""Liskov substitution battery across every registered AudioNode."""

import numpy as np

from main import DefaultPipelineCatalog
from src.dsp_core import AudioNode
from tests.support.registry_test_constants import RegistryTestConstants


class TestLiskovSubstitution:
    """Every registered node survives the same generic battery."""

    def test_every_node_runs_generic_battery(self) -> None:
        """Verify every catalog node implements AudioNode contract substitutably."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            silence = np.zeros(RegistryTestConstants.BLOCK, dtype=np.float32)
            clipping = np.full(RegistryTestConstants.BLOCK, 1.0, dtype=np.float32)
            for meta in registry.m_list_meta():
                node = registry.m_create(meta.m_node_id, RegistryTestConstants.RATE).m_get_data()
                assert node is not None
                assert node.m_get_node_id() == meta.m_node_id
                assert node.m_get_implementation_status() == meta.m_implementation_status
                for buf in (silence, clipping):
                    out = node.m_process(buf.copy())
                    assert out.shape == buf.shape and np.isfinite(out).all(), meta.m_node_id
                assert node.m_set_sample_rate(RegistryTestConstants.LOW_RATE).m_is_ok()
                assert node.m_reset() is True
                clone = node.m_create_audition_clone()
                assert isinstance(clone, AudioNode) and clone.m_get_node_id() == meta.m_node_id
                assert clone.m_sync_from(node) is True
                assert isinstance(node.m_get_telemetry().m_to_dict(), dict)
        except Exception:
            raise
        finally:
            pass
