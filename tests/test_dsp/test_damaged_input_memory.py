"""A damaged block of sound leaves nothing behind in the nodes that remember what they heard."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode

RATE = 48000
BLOCK = 256
BLOCKS = 40
DAMAGED_AT = 8 * BLOCK + 10  # the filters and the gate have settled by then


class TestDamagedInputMemory:
    """One bad sample counts as zero, so the blocks after it are unharmed."""

    @staticmethod
    def c_Run(node_class: Callable[..., AudioNode], signal: np.ndarray) -> np.ndarray:
        """Return the output of a new node of this class, block by block."""
        try:
            node = node_class(sample_rate=RATE)
            out = [
                node.m_process(signal[start : start + BLOCK].copy()).copy()
                for start in range(0, signal.shape[0], BLOCK)
            ]
            return np.concatenate(out)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("poison", [float("nan"), float("inf"), -float("inf")])
    @pytest.mark.parametrize(
        "node_class", [MicInputNode, NoiseGateNode, HighPassFilterNode, VirtualOutputNode]
    )
    def test_a_damaged_sample_counts_as_zero_from_then_on(
        self, node_class: Callable[..., AudioNode], poison: float
    ) -> None:
        """The output is finite and equals that of a node which got a zero in that place."""
        try:
            noise = (0.2 * np.random.default_rng(3).standard_normal(BLOCKS * BLOCK)).astype(
                np.float32
            )
            spoiled, zeroed = noise.copy(), noise.copy()
            spoiled[DAMAGED_AT] = poison
            zeroed[DAMAGED_AT] = 0.0
            out = self.c_Run(node_class, spoiled)
            expected = self.c_Run(node_class, zeroed)
            assert np.isfinite(out).all()
            assert float(np.max(np.abs(out[DAMAGED_AT:]))) > 0.0
            np.testing.assert_array_equal(out, expected)
        except Exception:
            raise
        finally:
            pass
