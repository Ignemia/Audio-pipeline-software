"""No node makes a new array for a block, apart from the known library calls listed here.

AGENTS.md forbids allocation on the audio thread. A few steps still allocate: SciPy filters and
the FFT return new arrays, two per-sample loops read their block as a Python list, and NumPy takes
buffers to convert between number types. They are left out of the strict check and held to a
stated size; everything around them must do without new arrays.
"""

import numpy as np
import pytest

from src.dsp_core import AudioNode, IReferenceAwareNode, NodeIds
from src.dsp_math import (
    BiquadSosCascade,
    DcBlockerFilter,
    DspUnitConverter,
    OnePoleRmsFollower,
    ProgramReleaseEnvelope,
    TruePeakOversampler,
)
from src.dsp_nodes.aec.echo_hop_processor import EchoHopProcessor
from src.dsp_nodes.compressor import CompressorBallisticsSmoother
from tests.support.allocation_meter import AllocationMeter
from tests.support.bypass_probe import BypassProbe
from tests.support.bypass_test_constants import BypassTestConstants

BLOCK = 8192
SMALL_BLOCK = 128
FEW_BLOCKS = 40  # the echo canceller searches its delay in every 16th
LEAK_BYTES = 8192
WARM_BLOCKS = 12
COPY_BYTES = BLOCK * np.dtype(np.float32).itemsize
KNOWN: tuple[tuple[type, str], ...] = (
    (BiquadSosCascade, "m_process_into"),
    (DcBlockerFilter, "m_process_into"),
    (OnePoleRmsFollower, "m_follow"),
    (TruePeakOversampler, "m_detect_peaks_into"),
    (CompressorBallisticsSmoother, "m_smooth_into"),
    (ProgramReleaseEnvelope, "m_process_into"),
    (DspUnitConverter, "s_DbToLinearInto"),
    (EchoHopProcessor, "m_process"),
)
# Bytes per sample that the known calls of a node hold at once; the others hold none.
KNOWN_BYTES_PER_SAMPLE: dict[str, int] = {
    NodeIds.INPUT: 24,  # DC blocker: input, output and difference in float64
    NodeIds.GATE: 8,  # side-chain filter
    NodeIds.HPF: 8,  # the filter itself
    NodeIds.EQ: 8,  # the curve, when one is set
    NodeIds.COMP: 64,  # two lists of the block
    NodeIds.LIMITER: 32,  # one list of the block
}
# The echo canceller works in hops of 128 samples, so its FFTs do not grow with the block.
ECHO_FFT_BYTES = 1_000_000


class TestNodeAllocation:
    """Every node with a bypass case, in its default and its other settings, after warm-up."""

    @staticmethod
    def c_RunBlock(node: AudioNode, sound: np.ndarray) -> bool:
        """Process one block; the echo canceller hears the same sound from the speakers."""
        try:
            if isinstance(node, IReferenceAwareNode):
                node.m_set_reference_buffer(sound, True)
            return node.m_process(sound).shape == sound.shape
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("node_id", "params"), BypassTestConstants.NODE_CASES)
    def test_many_blocks_leave_nothing_behind(
        self, node_id: str, params: dict[str, object]
    ) -> None:
        """T-NODE-08 for every node: 500 blocks hold no more than 40, to 18 bytes per block."""
        try:
            node = BypassProbe.s_Node(node_id, params)
            rng = np.random.default_rng(8)
            sound = rng.uniform(-0.3, 0.3, SMALL_BLOCK).astype(np.float32)

            def run_block() -> bool:
                """One more block of the running sound."""
                return self.c_RunBlock(node, sound)

            few = AllocationMeter.s_PeakBytes(run_block, repeats=FEW_BLOCKS)
            many = AllocationMeter.s_PeakBytes(run_block, repeats=500)
            assert many - few < LEAK_BYTES, (few, many)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("node_id", "params"), BypassTestConstants.NODE_CASES)
    def test_a_block_makes_no_array_outside_the_known_calls(
        self, node_id: str, params: dict[str, object]
    ) -> None:
        """Half a copy of the block would fail, also one that is given back at once."""
        try:
            node = BypassProbe.s_Node(node_id, params)
            rng = np.random.default_rng(1)
            sound = rng.uniform(-0.3, 0.3, BLOCK).astype(np.float32)
            for _ in range(WARM_BLOCKS):
                assert self.c_RunBlock(node, sound)

            def run_block() -> bool:
                """One more block of the running sound."""
                return self.c_RunBlock(node, sound)

            outside = AllocationMeter.s_PeakBytesOutside(run_block, KNOWN)
            assert outside < COPY_BYTES // 2, outside
            known = KNOWN_BYTES_PER_SAMPLE.get(node_id, 0) * BLOCK
            if node_id == NodeIds.AEC:
                known = ECHO_FFT_BYTES
            peak = AllocationMeter.s_PeakBytes(run_block, repeats=1)
            assert peak < known + COPY_BYTES // 2, peak
        except Exception:
            raise
        finally:
            pass

    def test_the_check_sees_a_copy_that_is_given_back(self) -> None:
        """A copy before, after or inside another method is found; one in a known call is not."""
        try:
            sound = np.ones(BLOCK, dtype=np.float32)
            work = np.zeros(BLOCK, dtype=np.float32)
            follower = OnePoleRmsFollower(BLOCK)

            def known_only() -> bool:
                """Only the filter makes an array."""
                return follower.m_follow(sound).shape == sound.shape

            def with_copy() -> bool:
                """The same with a copy next to it."""
                np.copyto(work, sound.copy())
                return known_only()

            assert AllocationMeter.s_PeakBytesOutside(known_only, KNOWN) < COPY_BYTES // 2
            assert AllocationMeter.s_PeakBytesOutside(with_copy, KNOWN) >= COPY_BYTES
        except Exception:
            raise
        finally:
            pass
