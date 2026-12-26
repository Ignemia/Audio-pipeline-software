"""RTA-R9: one tap for several listeners, fixed per block, each failure contained."""

import json
import time
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

import src.dsp_graph.audio_tap_fan_out.audio_tap_fan_out as fan_out_module
from src.audio import Float32WavFileWriter
from src.diagnostics import DebugSampleCaptureService
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_graph.audio_tap_fan_out import AudioTapFanOut
from src.visualizer.spectrum_tap import SpectrumTap
from tests.support.action_tap_sink import ActionTapSink
from tests.support.counting_lock import CountingLock
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.raising_tap_sink import RaisingTapSink
from tests.support.recording_audio_tap_sink import RecordingAudioTapSink

ORDER = ["raw", "input", "eq", "output"]
BLOCK = 480


class TestAudioTapFanOut:
    """The fan-out as the pipeline uses it: input -> eq (x2) -> output."""

    @staticmethod
    def c_Pipeline() -> AudioPipelineService:
        """A pipeline whose "eq" node doubles the signal."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("input", "In", 1.0))
            graph.m_register_node(DummyGainNode("eq", "Eq", 2.0))
            graph.m_register_node(DummyGainNode("output", "Out", 1.0))
            graph.m_replace_edges([GraphEdge("input", "eq"), GraphEdge("eq", "output")])
            return AudioPipelineService(graph, 48000, BLOCK)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Block(index: int) -> np.ndarray:
        """A block whose samples tell which block and position they are."""
        try:
            ramp = np.arange(index * BLOCK, (index + 1) * BLOCK)
            return (ramp * 1e-6).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_every_listener_gets_the_whole_block(self) -> None:
        """Two listeners see raw and every node output in processing order."""
        try:
            pipe = self.c_Pipeline()
            first, second = RecordingAudioTapSink(), RecordingAudioTapSink()
            assert pipe.m_add_tap_sink(first) and pipe.m_add_tap_sink(second)
            master = pipe.m_process_block(self.c_Block(0)).m_get_master_buffer()
            for sink in (first, second):
                assert [tap for tap, _ in sink.m_offers] == ORDER
                assert np.array_equal(sink.m_offers[2][1], self.c_Block(0) * 2.0)
            assert np.array_equal(master, self.c_Block(0) * 2.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("by_adding", [False, True])
    def test_listener_armed_mid_block_waits_for_the_next(self, by_adding: bool) -> None:
        """Armed (or added) after the raw offer: nothing in this block, all of the next."""
        try:
            pipe = self.c_Pipeline()
            late = RecordingAudioTapSink(armed=by_adding)

            def join_in() -> bool:
                """Arm or add the late listener while the block is running."""
                if by_adding:
                    return pipe.m_add_tap_sink(late)
                late.m_armed = True
                return True

            early = ActionTapSink(join_in)
            pipe.m_add_tap_sink(early)
            if not by_adding:
                pipe.m_add_tap_sink(late)
            pipe.m_process_block(self.c_Block(0))
            assert early.m_action_results == [True]
            assert late.m_offers == []
            pipe.m_process_block(self.c_Block(1))
            assert [tap for tap, _ in late.m_offers] == ORDER
        except Exception:
            raise
        finally:
            pass

    def test_listener_removed_mid_block_finishes_it(self) -> None:
        """The set of a running block is fixed; the removal holds from the next one."""
        try:
            pipe = self.c_Pipeline()
            leaving = RecordingAudioTapSink()
            pipe.m_add_tap_sink(ActionTapSink(lambda: pipe.m_remove_tap_sink(leaving)))
            pipe.m_add_tap_sink(leaving)
            pipe.m_process_block(self.c_Block(0))
            pipe.m_process_block(self.c_Block(1))
            assert [tap for tap, _ in leaving.m_offers] == ORDER
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("fail_on_armed", [False, True])
    def test_raising_listener_harms_nobody(self, fail_on_armed: bool) -> None:
        """RTA-R9: the neighbours on both sides and the audio stay exactly as without it."""
        try:
            pipe = self.c_Pipeline()
            before, after = RecordingAudioTapSink(), RecordingAudioTapSink()
            broken = RaisingTapSink(fail_on_armed)
            for sink in (before, broken, after):
                assert pipe.m_add_tap_sink(sink)
            master = pipe.m_process_block(self.c_Block(0)).m_get_master_buffer()
            assert np.array_equal(master, self.c_Block(0) * 2.0)
            for sink in (before, after):
                assert [tap for tap, _ in sink.m_offers] == ORDER
            assert broken.m_offer_calls == (0 if fail_on_armed else len(ORDER))
        except Exception:
            raise
        finally:
            pass

    def test_add_and_remove(self) -> None:
        """No double entry, no removal of strangers, silent when nobody is left."""
        try:
            fan_out = AudioTapFanOut()
            sink = RecordingAudioTapSink()
            assert not fan_out.m_begin_block() and not fan_out.m_remove_sink(sink)
            assert fan_out.m_add_sink(sink) and not fan_out.m_add_sink(sink)
            assert fan_out.m_begin_block() and fan_out.m_offer("raw", self.c_Block(0))
            assert len(sink.m_offers) == 1
            sink.m_armed = False
            assert not fan_out.m_begin_block() and not fan_out.m_offer("raw", self.c_Block(1))
            assert fan_out.m_remove_sink(sink) and not fan_out.m_remove_sink(sink)
            assert len(sink.m_offers) == 1
        except Exception:
            raise
        finally:
            pass

    def test_asking_does_not_change_the_running_block(self) -> None:
        """m_is_armed tells the present state; only m_begin_block decides who gets a block."""
        try:
            fan_out = AudioTapFanOut()
            early, late = RecordingAudioTapSink(), RecordingAudioTapSink(armed=False)
            assert fan_out.m_add_sink(early) and fan_out.m_add_sink(late)
            assert fan_out.m_begin_block()
            early.m_armed, late.m_armed = False, True
            assert fan_out.m_is_armed() and fan_out.m_offer("raw", self.c_Block(0))
            assert (len(early.m_offers), len(late.m_offers)) == (1, 0)
            late.m_armed = False
            assert not fan_out.m_is_armed()
        except Exception:
            raise
        finally:
            pass

    def test_r7_audio_path_takes_no_lock(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """RTA-R7: the edit lock is taken by add and remove, never by a block."""
        try:
            lock = CountingLock()
            with monkeypatch.context() as patch:
                patch.setattr(fan_out_module.threading, "Lock", lambda: lock)
                fan_out = AudioTapFanOut()
            tap = SpectrumTap()
            assert fan_out.m_add_sink(tap) and tap.m_arm(True) and lock.m_acquired == 1
            for index in range(20):
                assert fan_out.m_begin_block()
                fan_out.m_offer("raw", self.c_Block(index))
                assert fan_out.m_offer("eq", self.c_Block(index))
            assert lock.m_acquired == 1
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Finished(folder: Path, limit_s: float = 5.0) -> str:
        """Wait for the capture manifest to reach a final state."""
        try:
            end = time.monotonic() + limit_s
            manifest = folder / "manifest.json"
            state = ""
            while time.monotonic() < end and state not in ("DONE", "FAILED"):
                time.sleep(0.01)
                if manifest.exists():
                    try:
                        text = manifest.read_text(encoding="utf-8") or "{}"
                        state = json.loads(text).get("state", "")
                    except (OSError, json.JSONDecodeError):
                        continue
            return state
        except Exception:
            return ""
        finally:
            pass

    def test_r9_debug_capture_and_spectrum_work_together(self, tmp_path: Path) -> None:
        """A real capture armed mid-block starts both files at the next block; the tap goes on."""
        capture = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
        try:
            pipe = self.c_Pipeline()
            assert capture.m_start()
            tap = SpectrumTap()
            identifiers: list[str] = []

            def request_capture() -> bool:
                """Arm the debug capture while the first block is running."""
                answer = capture.m_request_capture(
                    ["raw", "eq"], 1.0, "both", frozenset({"eq"}), 48000, {}
                )
                manifest = answer.m_get_data()
                identifiers.append(manifest.m_get_capture_id() if manifest else "")
                return answer.m_is_ok()

            trigger = ActionTapSink(request_capture)
            for sink in (trigger, capture, tap):
                assert pipe.m_add_tap_sink(sink)
            assert tap.m_arm(True)
            for index in range(101):
                pipe.m_process_block(self.c_Block(index))
            assert trigger.m_action_results == [True]
            assert self.c_Finished(tmp_path / identifiers[0]) == "DONE"
            _, raw = wavfile.read(tmp_path / identifiers[0] / "raw.wav")
            _, after = wavfile.read(tmp_path / identifiers[0] / "eq.wav")
            assert np.array_equal(raw, np.concatenate([self.c_Block(i) for i in range(1, 101)]))
            assert np.array_equal(after, raw * 2.0)
            entered, left = np.zeros(65536, np.float32), np.zeros(65536, np.float32)
            count = tap.m_read_into(entered, left)
            assert count == 101 * BLOCK and np.array_equal(left[:count], entered[:count] * 2.0)
        except Exception:
            raise
        finally:
            capture.m_stop()
