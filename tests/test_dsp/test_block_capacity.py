"""Guards that no work buffer starts smaller than the largest block Settings offers."""

import pytest

from src.audio.enums import BufferSizePreset
from src.audio.master_output_constants import MasterOutputConstants
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_core import DspBaseConstants
from src.dsp_math import BypassCrossfader, DspPrimitiveConstants
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.io_common.io_node_constants import IoNodeConstants
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.passthrough.passthrough_constants import PassthroughConstants
from src.dsp_nodes.speech_gate import SpeechGateConstants
from src.dsp_output_controls import LevelStageConstants


class TestBlockCapacity:
    """A buffer below the largest block would allocate on the audio thread in its first block."""

    def test_the_maximum_is_the_largest_offered_block(self) -> None:
        """MAX_BLOCK_SAMPLES follows the Settings presets."""
        try:
            largest = max(preset.value for preset in BufferSizePreset)
            assert largest == DspBaseConstants.MAX_BLOCK_SAMPLES
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "start_size",
        [
            LevelStageConstants.INITIAL_RAMP_CAPACITY,
            AecConstants.INITIAL_SCRATCH_CAPACITY,
            CompressorConstants.INITIAL_SCRATCH_CAPACITY,
            GateConstants.INITIAL_SCRATCH_CAPACITY,
            IoNodeConstants.INITIAL_SCRATCH_CAPACITY,
            LimiterConstants.INITIAL_SCRATCH_CAPACITY,
            PassthroughConstants.INITIAL_SCRATCH_CAPACITY,
            HpfConstants.INITIAL_SCRATCH_CAPACITY,
            SpeechGateConstants.INITIAL_SCRATCH_CAPACITY,
            EqConstants.SCRATCH_CAPACITY,
            DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
            BypassCrossfader.INITIAL_BLOCK_SAMPLES,
            MasterOutputConstants.CALLBACK_SCRATCH_FRAMES,
            CliConstants.MAX_BLOCK,
        ],
    )
    def test_every_start_size_holds_the_largest_block(self, start_size: int) -> None:
        """Each work buffer and block limit reaches MAX_BLOCK_SAMPLES."""
        try:
            assert start_size >= DspBaseConstants.MAX_BLOCK_SAMPLES
        except Exception:
            raise
        finally:
            pass
