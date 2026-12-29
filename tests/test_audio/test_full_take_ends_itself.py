"""A take that can hold no more sound ends by itself, is saved and says why."""

import threading
import wave
from pathlib import Path

import numpy as np
import pytest

from src.audio import (
    DualTrackRecorderService,
    LoopbackReferenceService,
    RecorderConstants,
    RecordingManifestKeys,
    TakeFinisher,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection
from tests.support.mock_loopback_factory import MockLoopbackFactory

BLOCK = np.full(RecorderConstants.DISK_CHUNK_FRAMES, 0.25, dtype=np.float32)


class TestFullTakeEndsItself:
    """The writer thread ends a take at the longest duration and when the disk fails."""

    @staticmethod
    def c_WaitForWriter() -> bool:
        """Wait until the writer thread has ended, and with it the take."""
        try:
            for thread in threading.enumerate():
                if thread.name == RecorderConstants.WRITER_THREAD_NAME:
                    thread.join(timeout=30.0)
                    assert not thread.is_alive()
            return True
        except Exception:
            raise
        finally:
            pass

    def test_at_the_longest_duration(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nobody stops it: the take is saved with its reason, and the next one can start."""
        try:
            monkeypatch.setattr(RecorderConstants, "MAX_DURATION_SEC", 0.01)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            finisher = TakeFinisher(
                recorder,
                AudioPipelineService(graph_service=AudioGraphService()),
                LoopbackReferenceService(MockLoopbackFactory()),
            )
            assert recorder.m_start_recording(
                AuditionSelection(), end_full_take=finisher.m_end_full_take
            ).m_is_ok()
            sound = np.concatenate((BLOCK, BLOCK))
            assert recorder.m_push_aligned_pair(sound, -sound) == sound.shape[0]
            self.c_WaitForWriter()
            assert not recorder.m_is_recording()
            assert recorder.m_stop_recording().m_is_err()
            (manifest,) = recorder.m_get_library().m_list_recordings()
            assert manifest.m_frame_count == BLOCK.shape[0]
            assert manifest.m_notice == RecorderConstants.NOTICE_LONGEST_TAKE
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            assert recorder.m_stop_recording().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_a_late_end_leaves_the_next_take_alone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The user stops a full take first and starts another: the old end does not touch it."""
        may_end = threading.Event()
        try:
            monkeypatch.setattr(RecorderConstants, "MAX_DURATION_SEC", 0.01)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            wants_end, has_ended = threading.Event(), threading.Event()
            refusals: list[bool] = []

            def end_late(take_id: str) -> bool:
                """End the take only after the user was faster."""
                wants_end.set()
                assert may_end.wait(30.0)
                refusals.append(recorder.m_stop_recording(take_id=take_id).m_is_err())
                has_ended.set()
                return True

            started = recorder.m_start_recording(AuditionSelection(), end_full_take=end_late)
            assert started.m_is_ok()
            sound = np.concatenate((BLOCK, BLOCK))
            assert recorder.m_push_aligned_pair(sound, sound) == sound.shape[0]
            assert wants_end.wait(30.0)
            assert recorder.m_stop_recording().m_is_ok()
            assert recorder.m_start_recording(AuditionSelection.s_FromNodeIds(["eq"])).m_is_ok()
            may_end.set()
            assert has_ended.wait(30.0)
            assert refusals == [True]
            assert recorder.m_is_recording()
            assert recorder.m_stop_recording().m_is_ok()
        except Exception:
            raise
        finally:
            may_end.set()

    def test_a_take_ends_at_the_first_failed_write(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """A disk that fails once leaves no hole: only what is in both files counts, with why."""
        try:
            write_track = wave.Wave_write.writeframes
            writes: list[int] = []

            def refuse_the_fourth(track: wave.Wave_write, data: bytes) -> bool:
                """Fail for the processed track of the second chunk."""
                writes.append(len(data))
                if len(writes) == 4:
                    raise OSError("no space left")
                write_track(track, data)
                return True

            monkeypatch.setattr(wave.Wave_write, "writeframes", refuse_the_fourth)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            chunk = RecorderConstants.DISK_CHUNK_FRAMES
            sound = np.full(3 * chunk, 0.9, dtype=np.float32)
            sound[:chunk] = 0.25
            assert recorder.m_push_aligned_pair(sound, sound) == 3 * chunk
            self.c_WaitForWriter()
            assert not recorder.m_is_recording()
            (manifest,) = recorder.m_get_library().m_list_recordings()
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == chunk
            assert payload[RecordingManifestKeys.DROPPED_FRAMES] == 2 * chunk
            notice = str(payload[RecordingManifestKeys.NOTICE])
            assert RecorderConstants.NOTICE_WRITE_FAILED in notice
            assert any("no space left" in line for line in logged_failures)
            assert manifest.m_raw_levels.m_peak_dbfs == pytest.approx(-12.04, abs=0.1)
            assert manifest.m_processed_levels.m_peak_dbfs == pytest.approx(-12.04, abs=0.1)
        except Exception:
            raise
        finally:
            pass
