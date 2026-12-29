"""Unit tests for DualTrackRecorderService verifying sample-aligned WAV capture and security."""

import math
import threading
import wave
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from src.audio import (
    DualTrackRecorderService,
    RecorderConstants,
    RecorderStatus,
    RecordingLibrary,
    RecordingManifestKeys,
    TrackKind,
)
from src.audio.wav_track_writer import WavTrackWriter
from src.common import AtomicFileWriter
from src.dsp_graph import AuditionSelection
from src.dsp_math import AudioFormatAdapter, InputSampleType

PCM16_FULL_SCALE = 32768.0
PCM16_STEP = 1.01 / PCM16_FULL_SCALE  # rounding to 16 bit, both ways


class TestDualTrackRecorderService:
    """Validates synchronized Raw+Processed WAV files, dBFS deltas, and traversal guards."""

    @staticmethod
    def c_AssertTracks(
        recorder: DualTrackRecorderService, take_id: str, raw: np.ndarray, processed: np.ndarray
    ) -> bool:
        """Compare both files sample by sample with the sound that was recorded."""
        try:
            expected = {TrackKind.RAW_INPUT: raw, TrackKind.PROCESSED_MONITOR: processed}
            for kind, sound in expected.items():
                path = recorder.m_get_library().m_get_track_path(take_id, kind)
                with wave.open(str(path), "rb") as track:
                    pcm = np.frombuffer(track.readframes(track.getnframes()), dtype="<i2")
                np.testing.assert_allclose(pcm / PCM16_FULL_SCALE, sound, atol=PCM16_STEP)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_sample_aligned_dual_wav_capture_and_metrics(self, tmp_path: Path) -> None:
        """Verify synchronized dual WAV capture, frame parity, RMS delta, and delete."""
        try:
            recorder = DualTrackRecorderService(
                storage_dir=tmp_path, sample_rate=48000, environment_mode=None
            )
            assert recorder.m_get_status() == RecorderStatus.IDLE
            assert recorder.m_get_recorded_sec() == 0.0

            audition = AuditionSelection.s_FromNodeIds(["eq"])
            start_res = recorder.m_start_recording(
                audition=audition,
                node_params_snapshot={"eq": {"enabled": True, "params": {"gain": -6.0}}},
            )
            assert start_res.m_is_ok()
            rec_id = start_res.m_get_data()
            assert rec_id is not None
            assert recorder.m_is_recording() is True

            assert recorder.m_start_recording(audition=audition).m_is_err()

            total = 4800
            t = np.arange(total, dtype=np.float64) / 48000.0
            raw_sig = (0.8 * np.sin(2.0 * math.pi * 440.0 * t)).astype(np.float32)
            proc_sig = (raw_sig * 0.5).astype(np.float32)

            for idx in range(0, total, 128):
                pushed = recorder.m_push_aligned_pair(
                    raw_sig[idx : idx + 128], proc_sig[idx : idx + 128]
                )
                assert pushed == min(128, total - idx)

            stop_res = recorder.m_stop_recording()
            assert stop_res.m_is_ok()
            manifest = stop_res.m_get_data()
            assert manifest is not None
            assert recorder.m_get_status() == RecorderStatus.IDLE
            assert manifest.m_recording_id == rec_id
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == total
            assert abs(float(str(payload[RecordingManifestKeys.DURATION_SEC])) - 0.1) < 0.002
            assert abs(float(str(payload[RecordingManifestKeys.RMS_DELTA_DB])) - (-6.02)) < 0.1

            library = recorder.m_get_library()
            raw_path = library.m_get_audio_file_path(rec_id, TrackKind.RAW_INPUT).m_get_data()
            proc_path = recorder.m_get_library().m_get_audio_file_path(
                rec_id, TrackKind.PROCESSED_MONITOR
            ).m_get_data()
            assert raw_path is not None and raw_path.is_file()
            assert proc_path is not None and proc_path.is_file()

            with wave.open(str(raw_path), "rb") as w_raw, wave.open(
                str(proc_path), "rb"
            ) as w_proc:
                assert w_raw.getnchannels() == 1
                assert w_raw.getsampwidth() == 2
                assert w_raw.getframerate() == 48000
                assert w_raw.getnframes() == total
                assert w_proc.getnframes() == total
            self.c_AssertTracks(recorder, rec_id, raw_sig, proc_sig)

            listed = recorder.m_get_library().m_list_recordings()
            assert len(listed) == 1
            assert listed[0].m_recording_id == rec_id

            del_res = recorder.m_get_library().m_delete_recording(rec_id)
            assert del_res.m_is_ok()
            assert not raw_path.exists()
            assert not proc_path.exists()
            assert recorder.m_get_library().m_list_recordings() == []
        except Exception:
            raise
        finally:
            pass

    def test_a_rate_change_ends_the_take_at_its_own_rate(self, tmp_path: Path) -> None:
        """Both files and the description keep the first rate, and later sound stays out."""
        try:
            recorder = DualTrackRecorderService(
                storage_dir=tmp_path, sample_rate=48000, environment_mode=None
            )
            take_id = recorder.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take_id is not None
            block = np.full(480, 0.25, dtype=np.float32)
            assert recorder.m_push_aligned_pair(block, block) == 480
            assert recorder.m_set_stream_format(48000, 480) is True
            assert recorder.m_push_aligned_pair(block, block) == 480
            assert recorder.m_set_stream_format(96000, 480) is True
            assert recorder.m_push_aligned_pair(block, block) == 0

            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.SAMPLE_RATE] == 48000
            assert payload[RecordingManifestKeys.DURATION_SEC] == 0.02
            assert "sample rate" in str(payload[RecordingManifestKeys.NOTICE])
            library = recorder.m_get_library()
            raw_path = library.m_get_audio_file_path(take_id, TrackKind.RAW_INPUT).m_get_data()
            with wave.open(str(raw_path), "rb") as raw_track:
                assert raw_track.getframerate() == 48000
                assert raw_track.getnframes() == 960

            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            assert recorder.m_push_aligned_pair(block, block) == 480
            following = recorder.m_stop_recording().m_get_data()
            assert following is not None
            payload = following.m_to_dict()
            assert payload[RecordingManifestKeys.SAMPLE_RATE] == 96000
            assert RecordingManifestKeys.NOTICE not in payload
        except Exception:
            raise
        finally:
            pass

    def test_sound_the_disk_could_not_take_is_counted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A stalled disk fills the rings; what did not fit is in the description of the take."""
        try:
            disk_free = threading.Event()
            write_frames = WavTrackWriter.m_write_frames

            def write_when_free(
                writer: WavTrackWriter, raw_chunk: np.ndarray, proc_chunk: np.ndarray
            ) -> int:
                """Hold the writer thread until the disk answers again."""
                assert disk_free.wait(10.0)
                return write_frames(writer, raw_chunk, proc_chunk)

            monkeypatch.setattr(WavTrackWriter, "m_write_frames", write_when_free)
            recorder = DualTrackRecorderService(
                storage_dir=tmp_path, sample_rate=48000, environment_mode=None
            )
            take_id = recorder.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take_id is not None
            sound = np.linspace(-0.9, 0.9, 12 * 4096, dtype=np.float32)
            accepted: list[np.ndarray] = []
            for block in np.split(sound, 12):
                accepted.append(block[: recorder.m_push_aligned_pair(block, -block)])
            kept = np.concatenate(accepted)
            taken = kept.shape[0]
            assert taken < 12 * 4096
            disk_free.set()
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == taken
            assert payload[RecordingManifestKeys.DROPPED_FRAMES] == 12 * 4096 - taken
            assert "missing" in str(payload[RecordingManifestKeys.NOTICE])
            self.c_AssertTracks(recorder, take_id, kept, -kept)
            assert recorder.m_get_library().m_list_recordings()[0].m_to_dict() == payload
        except Exception:
            raise
        finally:
            pass

    def test_a_block_longer_than_the_usual_ring_fits(self, tmp_path: Path) -> None:
        """The rings grow with the block: an 8 kHz microphone at buffer 8192 gives 49152 frames."""
        try:
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            assert recorder.m_set_stream_format(48000, 49152) is True
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            block = np.full(49152, 0.25, dtype=np.float32)
            assert recorder.m_push_aligned_pair(block, block) == 49152
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            assert manifest.m_to_dict()[RecordingManifestKeys.FRAME_COUNT] == 49152
        except Exception:
            raise
        finally:
            pass

    def test_the_longest_take_says_where_it_ends(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A take that reached the length limit tells the user."""
        try:
            monkeypatch.setattr(RecorderConstants, "MAX_DURATION_SEC", 0.01)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            take_id = recorder.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take_id is not None
            block = np.linspace(-0.9, 0.9, 4096, dtype=np.float32)
            assert recorder.m_push_aligned_pair(block, -block) == 4096
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == 2048
            assert payload[RecordingManifestKeys.NOTICE] == RecorderConstants.NOTICE_LONGEST_TAKE
            self.c_AssertTracks(recorder, take_id, block[:2048], -block[:2048])
        except Exception:
            raise
        finally:
            pass

    def test_a_running_take_says_how_much_it_holds(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A page opened during a recording counts on from here; without a recording it is 0."""
        try:
            is_written = threading.Event()
            write_frames = WavTrackWriter.m_write_frames

            def write_and_tell(
                writer: WavTrackWriter, raw_chunk: np.ndarray, proc_chunk: np.ndarray
            ) -> int:
                """Tell when the whole block is in the files."""
                written = write_frames(writer, raw_chunk, proc_chunk)
                if writer.m_get_frames_written() == 4800:
                    is_written.set()
                return written

            monkeypatch.setattr(WavTrackWriter, "m_write_frames", write_and_tell)
            recorder = DualTrackRecorderService(
                storage_dir=tmp_path, sample_rate=48000, environment_mode=None
            )
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            block = np.full(4800, 0.25, dtype=np.float32)
            assert recorder.m_push_aligned_pair(block, block) == 4800
            assert is_written.wait(10.0)
            assert recorder.m_get_recorded_sec() == 0.1
            assert recorder.m_stop_recording().m_is_ok()
            assert recorder.m_get_recorded_sec() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_a_stop_without_a_recording_is_refused(self, tmp_path: Path) -> None:
        """Before the first take and after a stop: an error, no file, and no second result."""
        try:
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            refused = recorder.m_stop_recording()
            assert refused.m_is_err()
            assert refused.m_get_message() == RecorderConstants.MSG_NOT_RECORDING
            assert recorder.m_get_status() == RecorderStatus.IDLE
            assert list(tmp_path.iterdir()) == []
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            assert recorder.m_stop_recording().m_is_ok()
            assert recorder.m_stop_recording().m_is_err()
            assert len(recorder.m_get_library().m_list_recordings()) == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_folder_that_cannot_be_written_refuses_the_start(self, tmp_path: Path) -> None:
        """The reason is reported and nothing is recorded; once it works, the next take does too."""
        try:
            folder = tmp_path / "recordings"
            folder.write_text("a file where the folder should be", encoding="utf-8")
            recorder = DualTrackRecorderService(storage_dir=folder, environment_mode=None)
            refused = recorder.m_start_recording(audition=AuditionSelection())
            assert refused.m_is_err()
            assert folder.name in refused.m_get_message()
            assert recorder.m_get_status() == RecorderStatus.ERROR
            block = np.full(480, 0.25, dtype=np.float32)
            assert recorder.m_push_aligned_pair(block, block) == 0

            folder.unlink()
            take_id = recorder.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take_id is not None
            assert recorder.m_push_aligned_pair(block, -block) == 480
            assert recorder.m_stop_recording().m_is_ok()
            self.c_AssertTracks(recorder, take_id, block, -block)
        except Exception:
            raise
        finally:
            pass

    def test_path_traversal_recording_id_rejected(self, tmp_path: Path) -> None:
        """Verify unsafe path traversal recording IDs are rejected on read and delete."""
        try:
            library = RecordingLibrary(tmp_path)
            for bad_id in ("../etc/passwd", "..\\..\\secret", "a/b", "x"):
                assert library.m_get_audio_file_path(bad_id, TrackKind.RAW_INPUT).m_is_err()
                assert library.m_delete_recording(bad_id).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_broken_numbers_in_a_manifest_keep_the_take(self, tmp_path: Path) -> None:
        """A take with damaged numbers stays listed; its broken level reads as silence."""
        try:
            manifest_path = tmp_path / "rec_damaged_meta.json"
            manifest_path.write_text(
                '{"recording_id": "rec_damaged", "sample_rate": "fast", '
                '"raw_peak_dbfs": "loud", "raw_rms_dbfs": -20.0}',
                encoding="utf-8",
            )
            takes = RecordingLibrary(tmp_path).m_list_recordings()
            assert [take.m_recording_id for take in takes] == ["rec_damaged"]
            payload = takes[0].m_to_dict()
            assert payload[RecordingManifestKeys.SAMPLE_RATE] == 48000
            assert payload[RecordingManifestKeys.RAW_PEAK_DBFS] == -120.0
            assert payload[RecordingManifestKeys.RAW_RMS_DBFS] == -20.0
        except Exception:
            raise
        finally:
            pass

    def test_an_interrupted_manifest_leaves_no_half_file_and_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A disk that fails while the manifest is written leaves none, and the stop says so."""
        try:

            def refuse_to_finish(source: Path, target: Path) -> bool:
                """Fail before the finished file takes its name."""
                raise OSError(f"disk full: {source} -> {target}")

            monkeypatch.setattr(AtomicFileWriter, "s_Replace", staticmethod(refuse_to_finish))
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            assert recorder.m_stop_recording().m_is_err()
            assert recorder.m_get_status() == RecorderStatus.IDLE
            assert sorted(path.suffix for path in tmp_path.iterdir()) == [".wav", ".wav"]
        except Exception:
            raise
        finally:
            pass

    def test_a_chunk_that_cannot_be_converted_keeps_both_tracks_equal(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Neither file gets longer, nothing counts as written, and the take says it is short."""
        try:
            to_pcm = AudioFormatAdapter.s_Float32ToPcm

            def refuse_quiet_sound(
                samples: np.ndarray, sample_type: InputSampleType
            ) -> np.ndarray:
                """Fail for the processed track only."""
                if samples[0] < 0.3:
                    raise MemoryError("no memory")
                return to_pcm(samples, sample_type)

            monkeypatch.setattr(
                AudioFormatAdapter, "s_Float32ToPcm", staticmethod(refuse_quiet_sound)
            )
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            loud = np.full(480, 0.5, dtype=np.float32)
            assert recorder.m_push_aligned_pair(loud, loud * 0.5) == 480
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == 0
            assert payload[RecordingManifestKeys.DROPPED_FRAMES] == 480
            assert "10 ms" in str(payload[RecordingManifestKeys.NOTICE])
            for track in tmp_path.glob("*.wav"):
                with wave.open(str(track), "rb") as wav_file:
                    assert wav_file.getnframes() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_take_ends_at_the_first_failed_write(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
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
            take_id = recorder.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take_id is not None
            chunk = RecorderConstants.DISK_CHUNK_FRAMES
            sound = np.full(3 * chunk, 0.9, dtype=np.float32)
            sound[:chunk] = 0.25
            assert recorder.m_push_aligned_pair(sound, sound) == 3 * chunk
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            payload = manifest.m_to_dict()
            assert payload[RecordingManifestKeys.FRAME_COUNT] == chunk
            assert payload[RecordingManifestKeys.DROPPED_FRAMES] == 2 * chunk
            assert "no space left" in str(payload[RecordingManifestKeys.NOTICE])
            assert manifest.m_raw_levels.m_peak_dbfs == pytest.approx(-12.04, abs=0.1)
            assert manifest.m_processed_levels.m_peak_dbfs == pytest.approx(-12.04, abs=0.1)
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_close_still_closes_the_other_track(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both files are free afterwards, and the take says that its end may be missing."""
        try:
            tracks = [MagicMock(), MagicMock()]
            tracks[0].close.side_effect = OSError("drive removed")
            monkeypatch.setattr(wave, "open", MagicMock(side_effect=tracks))
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            assert recorder.m_start_recording(audition=AuditionSelection()).m_is_ok()
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            assert "drive removed" in manifest.m_notice
            tracks[1].close.assert_called_once()
        except Exception:
            raise
        finally:
            pass

    def test_second_track_that_cannot_open_leaves_no_file_behind(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A half-opened pair is closed and removed, so no empty take stays on disk."""
        try:
            raw_path = tmp_path / "take_raw.wav"
            proc_path = tmp_path / "take_processed.wav"
            real_open = wave.open

            def open_only_the_raw_track(path: str, mode: str) -> object:
                """Refuse the processed file, as a full disk would."""
                if path == str(proc_path):
                    raise OSError("disk full")
                return real_open(path, mode)

            monkeypatch.setattr(wave, "open", open_only_the_raw_track)
            writer = WavTrackWriter()
            opened = writer.m_open_pair(raw_path=raw_path, proc_path=proc_path, sample_rate=48000)
            assert opened.m_is_err()
            assert not raw_path.exists()
        except Exception:
            raise
        finally:
            pass
