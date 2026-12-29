"""A take that a crash cut off: the files as they are while it still runs are restored."""

import shutil
import time
from pathlib import Path

import numpy as np
import pytest

from src.audio import DualTrackRecorderService, TrackKind
from src.dsp_graph import AuditionSelection


class TestInterruptedTakeRestorer:
    """Nothing closes the copied files, as nothing closes those of an ended process."""

    BLOCK_FRAMES: int = 4800
    RAW_LEVEL: float = 0.5
    PROCESSED_LEVEL: float = 0.25
    GUARD_S: float = 10.0  # a writer that never writes fails the test instead of hanging it

    @classmethod
    def c_Record(cls, recorder: DualTrackRecorderService, blocks: int) -> bool:
        """Push blocks one by one and wait until each of them is in the files."""
        try:
            raw = np.full(cls.BLOCK_FRAMES, cls.RAW_LEVEL, dtype=np.float32)
            processed = np.full(cls.BLOCK_FRAMES, cls.PROCESSED_LEVEL, dtype=np.float32)
            for _ in range(blocks):
                already = recorder.m_get_recorded_sec()
                assert recorder.m_push_aligned_pair(raw, processed) == cls.BLOCK_FRAMES
                wanted = already + cls.BLOCK_FRAMES / 48000.0
                give_up_at = time.monotonic() + cls.GUARD_S
                while recorder.m_get_recorded_sec() < wanted - 1e-6:
                    assert time.monotonic() < give_up_at, "the take was not written"
                    time.sleep(0.002)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "blocks_after_processed_copy", [0, 1], ids=["equal-tracks", "shorter-processed"]
    )
    def test_the_files_of_a_running_take_are_restored(
        self, blocks_after_processed_copy: int, tmp_path: Path
    ) -> None:
        """Every frame that both files hold is listed, with the level of its track."""
        running = DualTrackRecorderService(tmp_path / "running", 48000, environment_mode=None)
        try:
            crashed = DualTrackRecorderService(tmp_path / "crashed", 48000, environment_mode=None)
            take = running.m_start_recording(audition=AuditionSelection()).m_get_data()
            assert take is not None
            (tmp_path / "crashed").mkdir(exist_ok=True)

            def Copy_Track(kind: TrackKind) -> str:
                """Take the file as it is now."""
                try:
                    return shutil.copyfile(
                        running.m_get_library().m_get_track_path(take, kind),
                        crashed.m_get_library().m_get_track_path(take, kind),
                    ).name
                except Exception:
                    raise
                finally:
                    pass

            self.c_Record(running, 2)
            Copy_Track(TrackKind.PROCESSED_MONITOR)
            self.c_Record(running, blocks_after_processed_copy)
            Copy_Track(TrackKind.RAW_INPUT)

            assert crashed.m_restore_interrupted_takes() == 1
            (listed,) = crashed.m_get_library().m_list_recordings()
            assert listed.m_recording_id == take
            manifest = listed.m_to_dict()
            assert manifest["frame_count"] == 2 * self.BLOCK_FRAMES
            for track, level in (("raw", self.RAW_LEVEL), ("proc", self.PROCESSED_LEVEL)):
                expected_db = 20.0 * np.log10(level)
                assert abs(float(str(manifest[f"{track}_peak_dbfs"])) - expected_db) < 0.05
                assert abs(float(str(manifest[f"{track}_rms_dbfs"])) - expected_db) < 0.05
        except Exception:
            raise
        finally:
            running.m_stop_recording()
