"""Node package public-name snapshots (refactor stage S4.3)."""

import src.dsp_nodes.aec as aec_pkg
import src.dsp_nodes.compressor as comp_pkg
import src.dsp_nodes.gate as gate_pkg
import src.dsp_nodes.highpass as hpf_pkg
import src.dsp_nodes.limiter as limiter_pkg
from tests.architecture.layout_rules import LayoutRules


class TestModuleLayout:
    """Public names of the node packages."""

    def test_aec_and_gate_public_names_unchanged(self) -> None:
        """Verify node package __all__ exports remain stable after decomposition."""
        try:
            assert set(aec_pkg.__all__) == LayoutRules.AEC_NAMES
            assert set(gate_pkg.__all__) == LayoutRules.GATE_NAMES
            assert set(comp_pkg.__all__) == LayoutRules.COMP_NAMES
            assert set(limiter_pkg.__all__) == LayoutRules.LIMITER_NAMES
            assert set(hpf_pkg.__all__) == LayoutRules.HPF_NAMES
            for name in LayoutRules.AEC_NAMES:
                assert hasattr(aec_pkg, name)
            for name in LayoutRules.GATE_NAMES:
                assert hasattr(gate_pkg, name)
            for name in LayoutRules.COMP_NAMES:
                assert hasattr(comp_pkg, name)
            for name in LayoutRules.LIMITER_NAMES:
                assert hasattr(limiter_pkg, name)
            for name in LayoutRules.HPF_NAMES:
                assert hasattr(hpf_pkg, name)
        except Exception:
            raise
        finally:
            pass
