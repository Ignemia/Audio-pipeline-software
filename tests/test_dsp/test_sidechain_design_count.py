"""The side-chain filters of compressor and gate are designed only when a corner moves."""

from collections.abc import Callable

import numpy as np
import pytest
from scipy import signal

from src.dsp_core import AudioNode
from src.dsp_math import BiquadDesigner, FilterKind
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.compressor.compressor_engine import CompressorEngine
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.gate.gate_block_processor import GateBlockProcessor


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

    @pytest.mark.parametrize(
        ("node_class", "engine_class", "method"),
        [
            (CompressorNode, CompressorEngine, "m_refresh"),
            (NoiseGateNode, GateBlockProcessor, "m_configure"),
        ],
    )
    def test_a_batch_reaches_the_signal_path_once(
        self,
        monkeypatch: pytest.MonkeyPatch,
        node_class: type[CompressorNode] | type[NoiseGateNode],
        engine_class: type[CompressorEngine] | type[GateBlockProcessor],
        method: str,
    ) -> None:
        """All values of a batch are handed over in one step, and sound like single changes."""
        try:
            batched, single = node_class(), node_class()
            values = batched.m_get_all_parameters()
            values.update({"attack": 7.0, "release": 77.0, "sidechainHpfHz": 123.0})
            for key, value in values.items():
                assert single.m_set_parameter(key, value).m_is_ok()

            original = getattr(engine_class, method)
            calls: list[int] = []

            def hand_over(*args: object, **kwargs: object) -> bool:
                """Count how often the settings are handed over."""
                try:
                    calls.append(1)
                    return bool(original(*args, **kwargs))
                finally:
                    pass

            monkeypatch.setattr(engine_class, method, hand_over)
            assert batched.m_apply_parameter_batch(values).m_is_ok()
            assert len(calls) == 1
            assert batched.m_get_all_parameters() == single.m_get_all_parameters()

            noise = np.random.default_rng(3).standard_normal((20, 480)).astype(np.float32) * 0.2
            for block in noise:
                np.testing.assert_array_equal(
                    batched.m_process(block).copy(), single.m_process(block)
                )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("node_class", "engine_class", "method"),
        [
            (CompressorNode, CompressorEngine, "m_refresh"),
            (NoiseGateNode, GateBlockProcessor, "m_configure"),
        ],
    )
    def test_a_refused_batch_keeps_the_old_values(
        self,
        monkeypatch: pytest.MonkeyPatch,
        node_class: type[CompressorNode] | type[NoiseGateNode],
        engine_class: type[CompressorEngine] | type[GateBlockProcessor],
        method: str,
    ) -> None:
        """A signal path that refuses the settings makes the whole batch fail."""
        try:
            node = node_class()
            before = node.m_get_all_parameters()
            original = getattr(engine_class, method)
            answers = [False]

            def refuse_first(*args: object, **kwargs: object) -> bool:
                """Refuse the batch, then take the old settings again."""
                try:
                    if answers:
                        return answers.pop()
                    return bool(original(*args, **kwargs))
                finally:
                    pass

            monkeypatch.setattr(engine_class, method, refuse_first)
            assert node.m_apply_parameter_batch({"attack": 7.0, "release": 77.0}).m_is_err()
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_a_preview_copy_reuses_the_design_of_its_node(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A moved corner is designed once for the node and its preview copy together."""
        try:
            node = CompressorNode()
            preview = node.m_create_audition_clone()
            original: Callable[..., np.ndarray] = signal.butter
            designs: list[float] = []

            def design(order: int, cutoff: float, **options: str) -> np.ndarray:
                """Count the designs."""
                try:
                    designs.append(cutoff)
                    return original(order, cutoff, **options)
                finally:
                    pass

            monkeypatch.setattr(signal, "butter", design)
            assert node.m_set_parameter("sidechainHpfHz", 137.5).m_is_ok()
            assert preview.m_sync_from(node)
            assert len(designs) == 1
        except Exception:
            raise
        finally:
            pass
