"""A disk that stalls when a take ends: nothing is lost, and only one thread writes."""

import threading
import wave
from pathlib import Path

import numpy as np
import pytest

from src.audio import DualTrackRecorderService, RecorderConstants, RecorderStatus, TrackKind
from src.dsp_core import StatusCode
from src.dsp_graph import AuditionSelection

WAIT_S = 30.0
PCM16_FULL_SCALE = 32768.0
CHUNK = RecorderConstants.DISK_CHUNK_FRAMES
SOUND = np.linspace(-0.9, 0.9, 4 * CHUNK, dtype=np.float32)


class TestStalledDiskAtTheStop:
    """The stop gives up waiting; the writer thread saves the take once the disk answers."""

    @staticmethod
    def c_FindWriters() -> list[threading.Thread]:
        """Return the writer threads that live."""
        try:
            name = RecorderConstants.WRITER_THREAD_NAME
            return [thread for thread in threading.enumerate() if thread.name == name]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ReadTrack(
        recorder: DualTrackRecorderService, take_id: str, kind: TrackKind
    ) -> np.ndarray:
        """Return the sound of one file."""
        try:
            path = recorder.m_get_library().m_get_track_path(take_id, kind)
            with wave.open(str(path), "rb") as track:
                pcm = np.frombuffer(track.readframes(track.getnframes()), dtype="<i2")
            return pcm / PCM16_FULL_SCALE
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("stalled_call", ["writeframes", "close"])
    def test_the_take_is_saved_whole_once_the_disk_answers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stalled_call: str
    ) -> None:
        """QUALITY-AUDIO-26: the stop says so, a new take waits, and both files are complete."""
        may_answer, is_stalled = threading.Event(), threading.Event()
        try:
            disk_call = getattr(wave.Wave_write, stalled_call)

            def stall(track: wave.Wave_write, *data: bytes) -> object:
                """Hold the call until the disk answers."""
                try:
                    is_stalled.set()
                    assert may_answer.wait(WAIT_S)
                    return disk_call(track, *data)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(RecorderConstants, "WRITER_JOIN_TIMEOUT_SEC", 0.05)
            monkeypatch.setattr(wave.Wave_write, stalled_call, stall)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            take_id = recorder.m_start_recording(AuditionSelection()).m_get_data()
            assert take_id is not None
            assert recorder.m_push_aligned_pair(SOUND, -SOUND) == SOUND.size
            stopped = recorder.m_stop_recording(notice=RecorderConstants.NOTICE_MIC_CHANGED)
            assert is_stalled.wait(WAIT_S)
            assert stopped.m_get_message() == RecorderConstants.MSG_SAVED_LATER
            assert recorder.m_get_status() == RecorderStatus.FINALIZING
            assert recorder.m_push_aligned_pair(SOUND, SOUND) == 0
            assert recorder.m_get_library().m_list_recordings() == []

            (writer,) = self.c_FindWriters()
            refused = recorder.m_start_recording(AuditionSelection())
            assert refused.m_get_code() == StatusCode.CONFLICT
            assert self.c_FindWriters() == [writer]

            may_answer.set()
            writer.join(WAIT_S)
            (manifest,) = recorder.m_get_library().m_list_recordings()
            assert manifest.m_recording_id == take_id
            assert manifest.m_frame_count == SOUND.size
            assert manifest.m_dropped_frames == 0
            assert manifest.m_notice == RecorderConstants.NOTICE_MIC_CHANGED
            tracks = {TrackKind.RAW_INPUT: SOUND, TrackKind.PROCESSED_MONITOR: -SOUND}
            for kind, sound in tracks.items():
                heard = self.c_ReadTrack(recorder, take_id, kind)
                np.testing.assert_allclose(heard, sound, atol=1.01 / PCM16_FULL_SCALE)
            monkeypatch.undo()
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            assert recorder.m_stop_recording().m_is_ok()
        except Exception:
            raise
        finally:
            may_answer.set()
