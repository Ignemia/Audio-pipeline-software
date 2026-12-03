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
        registry = DefaultPipelineCatalog.build_registry()
        for meta in registry.list_meta():
            node = registry.create(meta.node_id, CloneTestConstants.RATE).get_data()
            assert node is not None
            node.set_enabled(False)
            node.set_config_mode(NodeConfigMode.ADVANCED)
            clone = node.create_audition_clone()
            assert type(clone) is type(node)
            assert clone.get_node_id() == node.get_node_id() and clone.get_name() == node.get_name()
            assert clone.get_implementation_status() == node.get_implementation_status()
            assert clone.is_enabled() is False
            assert clone.get_config_mode() == NodeConfigMode.ADVANCED
            assert clone.get_sample_rate() == node.get_sample_rate()
            assert clone.get_all_parameters() == node.get_all_parameters()

    def test_clone_state_is_independent(self) -> None:
        registry = DefaultPipelineCatalog.build_registry()
        node = registry.create("input", CloneTestConstants.RATE).get_data()
        assert node is not None
        node.set_parameter(CloneTestConstants.PARAM_TRIM, CloneTestConstants.TRIM_VALUE)
        clone = node.create_audition_clone()
        tone = np.full(CloneTestConstants.BLOCK, CloneTestConstants.TONE, dtype=np.float32)
        clone.process(tone.copy())
        assert clone.get_telemetry().to_dict()["custom_metrics"]["dc_offset_est"] != 0.0
        assert node.get_telemetry().to_dict()["custom_metrics"].get("dc_offset_est", 0.0) == 0.0
        clone.set_parameter(CloneTestConstants.PARAM_TRIM, 0.0)
        assert (
            node.get_all_parameters()[CloneTestConstants.PARAM_TRIM]
            == CloneTestConstants.TRIM_VALUE
        )
