"""The side-chain filters of compressor and gate are designed only when a corner moves."""

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_math import BiquadDesigner, FilterKind
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.gate import NoiseGateNode


class TestSidechainDesignCount:
    """A design takes too long to repeat it for every value of a full batch."""

    RATE: int = 44100

    @pytest.mark.parametrize(
        ("node", "other_key", "corner_key", "filters"),
        [
            (CompressorNode(), "makeup", "sidechainHpfHz", 1),
            (NoiseGateNode(), "attack", "sidechainHpfHz", 2),
        ],
    )
    def test_only_a_moved_corner_is_designed(
        self,
        monkeypatch: pytest.MonkeyPatch,
        node: AudioNode,
        other_key: str,
        corner_key: str,
        filters: int,
    ) -> None:
        """A full batch for another slider designs nothing, in the preview copy neither."""
        try:
            original = BiquadDesigner.s_ButterSos
            designs: list[float] = []

            def design(kind: FilterKind, order: int, normalized_cutoff: float) -> np.ndarray:
                """Count the designs."""
                try:
                    designs.append(normalized_cutoff)
                    return original(kind, order, normalized_cutoff)
                finally:
                    pass

            preview = node.m_create_audition_clone()
            monkeypatch.setattr(BiquadDesigner, "s_ButterSos", staticmethod(design))
            settings = node.m_get_all_parameters()
            settings[other_key] = 7.0
            assert node.m_apply_parameter_batch(dict(settings)).m_is_ok()
            assert preview.m_sync_from(node)
            assert designs == []

            settings[corner_key] = 123.0
            assert node.m_apply_parameter_batch(dict(settings)).m_is_ok()
            assert len(designs) == filters
            assert node.m_set_sample_rate(self.RATE).m_is_ok()
            assert len(designs) == 2 * filters
        except Exception:
            raise
        finally:
            pass
