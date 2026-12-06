"""Audition clone by construction (refactor stage S4.4-C)."""

import numpy as np

from main import DefaultPipelineCatalog
from src.dsp_core import NodeConfigMode


class CloneTestConstants:
    """Geometry for clone tests."""

    RATE: int = 48000
    BLOCK: int = 128
    TONE: float = 0.3
    PARAM_TRIM: str = "trim"
    TRIM_VALUE: float = 6.0


class TestCloneByConstruction:
    """Every node clones with equal configuration and independent DSP state."""

    def test_clone_preserves_configuration_for_every_node(self) -> None:
        registry = DefaultPipelineCatalog.s_BuildRegistry()
        for meta in registry.m_list_meta():
            node = registry.m_create(meta.m_node_id, CloneTestConstants.RATE).m_get_data()
            assert node is not None
            node.m_set_enabled(False)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            clone = node.m_create_audition_clone()
            assert type(clone) is type(node)
            assert (
                clone.m_get_node_id() == node.m_get_node_id()
                and clone.m_get_name() == node.m_get_name()
            )
            assert clone.m_get_implementation_status() == node.m_get_implementation_status()
            assert clone.m_is_enabled() is False
            assert clone.m_get_config_mode() == NodeConfigMode.ADVANCED
            assert clone.m_get_sample_rate() == node.m_get_sample_rate()
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()

    def test_clone_state_is_independent(self) -> None:
        registry = DefaultPipelineCatalog.s_BuildRegistry()
        node = registry.m_create("input", CloneTestConstants.RATE).m_get_data()
        assert node is not None
        node.m_set_parameter(CloneTestConstants.PARAM_TRIM, CloneTestConstants.TRIM_VALUE)
        clone = node.m_create_audition_clone()
        tone = np.full(CloneTestConstants.BLOCK, CloneTestConstants.TONE, dtype=np.float32)
        clone.m_process(tone.copy())
        assert clone.m_get_telemetry().m_to_dict()["custom_metrics"]["dc_offset_est"] != 0.0
        assert node.m_get_telemetry().m_to_dict()["custom_metrics"].get("dc_offset_est", 0.0) == 0.0
        clone.m_set_parameter(CloneTestConstants.PARAM_TRIM, 0.0)
        assert (
            node.m_get_all_parameters()[CloneTestConstants.PARAM_TRIM]
            == CloneTestConstants.TRIM_VALUE
        )
