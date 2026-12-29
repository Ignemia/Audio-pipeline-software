"""The buffers of the DSP worker have their size before its first block (ARCH-R4-01)."""

from unittest.mock import Mock

import numpy as np
import pytest

from src.audio import (
    AudioEngineConfig,
    EngineBlockProcessor,
    IMonitorBlockSink,
    IOutputBlockSink,
    IReferenceBlockSource,
    LoopbackReadState,
    MicrophoneLink,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService
from src.visualizer import TelemetryCollectorService


class TestEngineBlockProcessor:
    """A block of a slow microphone grows on its way to the engine rate."""

    @pytest.mark.parametrize("input_rate", [8000, 16000, 44100, 48000])
    def test_the_first_block_does_not_grow_the_speaker_block(self, input_rate: int) -> None:
        """An array made on the DSP worker is as long as its block; the prepared one is longer."""
        try:
            config = AudioEngineConfig(m_input_sample_rate=input_rate)
            block_size = config.m_get_buffer_size_samples()
            speaker_blocks: list[np.ndarray] = []

            def read_speaker(destination: np.ndarray, _count: int) -> LoopbackReadState:
                """Keep the block the DSP worker wants filled."""
                try:
                    speaker_blocks.append(destination)
                    return LoopbackReadState.SILENT
                except Exception:
                    raise
                finally:
                    pass

            reference = Mock(spec=IReferenceBlockSource)
            reference.m_read_aligned_block.side_effect = read_speaker
            reference.m_update_sample_rate.return_value = ServiceResult.s_Ok(True)
            pipeline = Mock(spec=AudioPipelineService)
            pipeline.m_update_sample_rate.return_value = ServiceResult.s_Ok(True)
            processor = EngineBlockProcessor(
                read_config=lambda: config,
                microphone=Mock(spec=MicrophoneLink),
                pipeline=pipeline,
                telemetry=Mock(spec=TelemetryCollectorService),
                reference=reference,
                monitor=Mock(spec=IMonitorBlockSink),
                outputs=Mock(spec=IOutputBlockSink),
                recorder=None,
            )
            assert processor.m_prepare(config)
            for _ in range(3):
                assert processor.m_process_block()
            prepared = speaker_blocks[0].base
            assert prepared is not None
            assert prepared.shape[0] > max(block.shape[0] for block in speaker_blocks)
            assert all(block.base is prepared for block in speaker_blocks)
            assert speaker_blocks[1].shape[0] >= block_size * config.m_sample_rate // input_rate - 1
        except Exception:
            raise
        finally:
            pass
