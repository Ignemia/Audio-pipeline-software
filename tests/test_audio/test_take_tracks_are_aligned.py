"""Both tracks of a take hold the same moment at the same place, whatever the filters delay."""

import wave
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from src.audio import DualTrackRecorderService, RecorderConstants, TrackKind
from src.dsp_core import AudioNode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphEdge,
)
from src.dsp_math import RingCopy
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.stub_delay_node import StubDelayNode

RATE = 48000
BLOCK = 480
STUB_DELAY = 5000  # longer than several blocks and no multiple of one


class TestTakeTracksAreAligned:
    """An impulse is recorded through a chain with delay and looked up in both files."""

    @staticmethod
    def c_Pipeline(*nodes: AudioNode) -> AudioPipelineService:
        """Return a pipeline that runs input -> nodes -> output."""
        try:
            graph = AudioGraphService()
            chain = (
                PassthroughAudioNode("input", "Mic Input"),
                *nodes,
                PassthroughAudioNode("output", "Virtual Output"),
            )
            for node in chain:
                assert graph.m_register_node(node).m_is_ok()
            edges = [
                GraphEdge(source.m_get_node_id(), target.m_get_node_id())
                for source, target in pairwise(chain)
            ]
            assert graph.m_replace_edges(edges).m_is_ok()
            return AudioPipelineService(graph, RATE, BLOCK)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Record(
        recorder: DualTrackRecorderService, pipeline: AudioPipelineService, sound: np.ndarray
    ) -> bool:
        """Send the sound through the pipeline into the running take, block by block."""
        try:
            for block in np.split(sound, sound.shape[0] // BLOCK):
                output = pipeline.m_process_block(block)
                delay = output.m_get_monitor_delay_samples()
                pushed = recorder.m_push_aligned_pair(block, output.m_monitor_buffer, delay)
                assert pushed == BLOCK
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Peaks(recorder: DualTrackRecorderService, take_id: str) -> tuple[int, int, int]:
        """Return where the impulse stands in the raw and the processed file, and their length."""
        try:
            tracks: list[np.ndarray] = []
            for kind in (TrackKind.RAW_INPUT, TrackKind.PROCESSED_MONITOR):
                path = recorder.m_get_library().m_get_track_path(take_id, kind)
                with wave.open(str(path), "rb") as track:
                    pcm = np.frombuffer(track.readframes(track.getnframes()), dtype="<i2")
                tracks.append(np.abs(pcm.astype(np.int32)))
            assert tracks[0].shape == tracks[1].shape
            return int(np.argmax(tracks[0])), int(np.argmax(tracks[1])), tracks[0].shape[0]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "selection",
        [
            AuditionSelection(),
            AuditionSelection.s_FromNodeIds(["comp"]),
            AuditionSelection.s_FromNodeIds([], AuditionMode.MULTI_SUBCHAIN),
        ],
        ids=["master", "one node", "raw bypass"],
    )
    def test_an_impulse_stands_at_the_same_sample(
        self, tmp_path: Path, selection: AuditionSelection
    ) -> None:
        """Through real look-ahead nodes and a long delay, for the master, one node and none."""
        try:
            compressor = CompressorNode()
            assert compressor.m_set_parameter(CompressorParamKeys.LOOKAHEAD, 5.0).m_is_ok()
            assert compressor.m_get_latency_samples() > 0
            limiter = PeakLimiterNode()
            assert limiter.m_get_latency_samples() > 0
            pipeline = self.c_Pipeline(StubDelayNode(STUB_DELAY), compressor, limiter)
            switched = AuditionSwitcher.s_Switch(pipeline, selection)
            assert switched.m_is_ok()
            silence = np.zeros(20 * BLOCK, dtype=np.float32)
            for block in np.split(silence, 20):  # the crossfade to the selection ends here
                pipeline.m_process_block(block)

            recorder = DualTrackRecorderService(tmp_path, RATE, environment_mode=None)
            take_id = recorder.m_start_recording(selection).m_get_data()
            assert take_id is not None
            sound = np.zeros(40 * BLOCK, dtype=np.float32)
            sound[7001] = 0.5
            self.c_Record(recorder, pipeline, sound)
            assert recorder.m_stop_recording().m_is_ok()
            raw_at, processed_at, _ = self.c_Peaks(recorder, take_id)
            assert (raw_at, processed_at) == (7001, 7001)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("before", "after"), [(0, STUB_DELAY), (STUB_DELAY, 700)])
    def test_a_delay_that_changes_during_the_take(
        self, tmp_path: Path, before: int, after: int
    ) -> None:
        """A filter switched on or off while recording: what comes later is aligned again."""
        try:
            recorder = DualTrackRecorderService(tmp_path, RATE, environment_mode=None)
            take_id = recorder.m_start_recording(AuditionSelection()).m_get_data()
            assert take_id is not None
            silence = np.zeros(20 * BLOCK, dtype=np.float32)
            self.c_Record(recorder, self.c_Pipeline(StubDelayNode(before)), silence)
            sound = np.zeros(40 * BLOCK, dtype=np.float32)
            sound[7001] = 0.5
            self.c_Record(recorder, self.c_Pipeline(StubDelayNode(after)), sound)
            assert recorder.m_stop_recording().m_is_ok()
            raw_at, processed_at, frames = self.c_Peaks(recorder, take_id)
            assert raw_at == processed_at == silence.shape[0] + 7001
            assert frames == silence.shape[0] + sound.shape[0] - after
        except Exception:
            raise
        finally:
            pass

    def test_a_take_shorter_than_the_delay_says_so(self, tmp_path: Path) -> None:
        """Nothing of what was said has left the filters yet."""
        try:
            recorder = DualTrackRecorderService(tmp_path, RATE, environment_mode=None)
            assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
            sound = np.zeros(2 * BLOCK, dtype=np.float32)
            self.c_Record(recorder, self.c_Pipeline(StubDelayNode(STUB_DELAY)), sound)
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            assert manifest.m_frame_count == 0
            assert manifest.m_notice == RecorderConstants.NOTICE_TOO_SHORT
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("failing_copy", "raw_blocks", "processed_blocks"),
        [(3, (1, 3, 4), (1, 3, 4)), (4, (1, 2, 3, 4), (1, 0, 3, 4))],
        ids=["raw", "processed"],
    )
    def test_a_block_that_fails_is_counted_and_shifts_nothing(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        failing_copy: int,
        raw_blocks: tuple[int, ...],
        processed_blocks: tuple[int, ...],
    ) -> None:
        """ARCH-R3-15: a copy into one ring fails once; what comes later is aligned."""
        try:
            copy_in = RingCopy.s_CopyIn
            copies: list[int] = []

            def fail_once(ring: np.ndarray, start: int, src: np.ndarray, count: int) -> int:
                """Refuse one copy; every block makes one for each track."""
                try:
                    copies.append(count)
                    if len(copies) == failing_copy:
                        raise RuntimeError("copy failed")
                    return copy_in(ring, start, src, count)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(RingCopy, "s_CopyIn", staticmethod(fail_once))
            recorder = DualTrackRecorderService(tmp_path, RATE, environment_mode=None)
            take_id = recorder.m_start_recording(AuditionSelection()).m_get_data()
            assert take_id is not None
            for number in range(1, 5):
                block = np.full(BLOCK, number / 8, dtype=np.float32)
                taken = recorder.m_push_aligned_pair(block, block)
                assert taken == (0 if number == 2 else BLOCK)
            manifest = recorder.m_stop_recording().m_get_data()
            assert manifest is not None
            assert manifest.m_dropped_frames == BLOCK
            assert manifest.m_notice == RecorderConstants.NOTICE_BLOCKS_FAILED.format(lost_ms=10)
            expected = {
                TrackKind.RAW_INPUT: raw_blocks,
                TrackKind.PROCESSED_MONITOR: processed_blocks,
            }
            for kind, numbers in expected.items():
                path = recorder.m_get_library().m_get_track_path(take_id, kind)
                with wave.open(str(path), "rb") as track:
                    pcm = np.frombuffer(track.readframes(track.getnframes()), dtype="<i2")
                heard = np.round(pcm / 32768.0 * 8).astype(int)
                np.testing.assert_array_equal(heard, np.repeat(numbers, BLOCK))
        except Exception:
            raise
        finally:
            pass
