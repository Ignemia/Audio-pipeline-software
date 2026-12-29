"""A break of the microphone ends a running recording, which is saved and says why."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    AudioEngineStatus,
    BrowserAudioStreamService,
    DualTrackRecorderService,
    RecorderConstants,
    RecordingManifestKeys,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory

BLOCK = np.full(480, 0.25, dtype=np.float32)


class TestTakeEndsWithMicrophone:
    """The engine closes the microphone while a recording runs."""

    @staticmethod
    def c_Record(tmp_path: Path) -> tuple[AudioEngineService, DualTrackRecorderService]:
        """Return a running engine whose recorder holds one block."""
        try:
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            engine = AudioEngineService(
                pipeline=AudioPipelineService(graph_service=AudioGraphService()),
                telemetry=TelemetryCollectorService(),
                browser_stream=BrowserAudioStreamService(chunk_frames=256),
                recorder=recorder,
                stream_factory=MockAudioStreamFactory(),
                config=AudioEngineConfig(m_input_device_index=1),
            )
            assert engine.m_start().m_is_ok()
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            assert recorder.m_push_aligned_pair(BLOCK, BLOCK) == 480
            return (engine, recorder)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("is_lost", "notice"),
        [
            (True, RecorderConstants.NOTICE_MIC_LOST),
            (False, RecorderConstants.NOTICE_MIC_CHANGED),
        ],
    )
    def test_the_take_is_saved_with_the_reason(
        self, tmp_path: Path, is_lost: bool, notice: str
    ) -> None:
        """A lost and a changed microphone end the take; nothing recorded later is joined to it."""
        engine, recorder = self.c_Record(tmp_path)
        try:
            if is_lost:
                assert engine.m_stop(AudioEngineStatus.INPUT_LOST).m_is_ok()
            else:
                other = replace(engine.m_get_config(), m_input_device_index=2)
                assert engine.m_reconfigure(other).m_is_ok()
                assert engine.m_is_running()
            assert not recorder.m_is_recording()
            assert recorder.m_push_aligned_pair(BLOCK, BLOCK) == 0
            (description,) = tmp_path.glob(f"*{RecorderConstants.META_SUFFIX}")
            saved = json.loads(description.read_text(encoding="utf-8"))
            assert saved[RecordingManifestKeys.FRAME_COUNT] == 480
            assert saved[RecordingManifestKeys.NOTICE] == notice
        except Exception:
            raise
        finally:
            engine.m_stop()

    def test_a_stop_without_a_recording_saves_nothing(self, tmp_path: Path) -> None:
        """The user's own stop keeps its take as it is, and the engine adds no second one."""
        engine, recorder = self.c_Record(tmp_path)
        try:
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None and manifest.m_notice == ""
            assert engine.m_stop().m_is_ok()
            assert len(recorder.m_get_library().m_list_recordings()) == 1
        except Exception:
            raise
        finally:
            engine.m_stop()
