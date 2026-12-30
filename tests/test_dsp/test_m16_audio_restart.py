"""Audio stops and starts: previews and the loader keep working, the audio thread only asks."""

import threading
import time
from typing import Any

import numpy as np
import pytest

from src.dsp_core import AudioNode, DspLog, ServiceResult
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseInferenceWorker,
    DenoiseNode,
    DenoiseParamKeys,
)
from src.dsp_nodes.denoise.denoise_engine_switch import DenoiseEngineSwitch
from src.dsp_nodes.denoise.denoise_preview_copies import DenoisePreviewCopies
from src.dsp_nodes.denoise.denoise_stream_aligner import DenoiseStreamAligner
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.recording_dsp_log_sink import RecordingDspLogSink

GAIN = 0.25
TIMEOUT_S = 5.0


class TestAudioRestart:
    """Scripted engine, no model."""

    def m_make(self) -> Any:
        """Return a node that has not loaded anything yet; its engine quarters the voice."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=GAIN))
            node = DenoiseNode(**DenoiseHarness.s_Parts(factory))
            assert node.m_apply_parameter_batch(
                {DenoiseParamKeys.LIMIT: DenoiseHarness.WET_ONLY_DB}
            ).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    def m_hears_clean_voice(self, node: Any) -> bool:
        """Play a tone until the engine's quieter output comes back."""
        try:
            tone = DenoiseHarness.s_Tone(0.01)
            deadline = time.perf_counter() + TIMEOUT_S
            while time.perf_counter() < deadline:
                out = node.m_process(tone.copy())
                if 0.1 < float(np.max(np.abs(out))) < 0.2:
                    return True
                time.sleep(0.01)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_a_load_that_ends_during_a_rate_change_stays_switched_in(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A device change can fall into the last moment of a load."""
        node = self.m_make()
        racers: list[threading.Thread] = []
        set_rate = DenoiseStreamAligner.m_set_sample_rate

        def Racing_Rate(stream: DenoiseStreamAligner, *args: Any) -> bool:
            """Let the load end while the node takes the new rate."""
            try:
                if not racers:
                    racers.append(threading.Thread(target=node.m_load_engine))
                    racers[0].start()
                    racers[0].join(0.5)
                return set_rate(stream, *args)
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(DenoiseStreamAligner, "m_set_sample_rate", Racing_Rate)
            assert node.m_set_sample_rate(44100).m_is_ok()
            racers[0].join(TIMEOUT_S)
            assert node.m_get_latency_samples() > 0  # 0: loaded, but left switched off for good
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_a_rate_refused_at_the_start_is_logged_and_tried_again(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The start goes on at the old rate and says so; the next start takes the new one."""
        node = self.m_make()
        old_rate, new_rate = DenoiseHarness.RATE, 44100
        refusal = ServiceResult.s_Err("busy", data=False)
        sink = RecordingDspLogSink()
        try:
            assert node.m_load_engine().m_is_ok()
            with monkeypatch.context() as patch:
                patch.setattr(DenoiseInferenceWorker, "m_stop", lambda _worker: refusal)
                assert node.m_set_sample_rate(new_rate).m_is_err()
            DspLog.s_InstallSink(sink)
            with monkeypatch.context() as patch:
                patch.setattr(AudioNode, "m_set_sample_rate", lambda _node, _rate: refusal)
                assert node.m_start_async_worker().m_is_ok()
            assert DenoiseConstants.MSG_RATE_REFUSED in [entry[2] for entry in sink.m_entries]
            assert node.m_get_sample_rate() == old_rate
            assert node.m_stop_async_worker().m_is_ok()
            assert node.m_start_async_worker().m_is_ok()
            assert node.m_get_sample_rate() == new_rate
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            node.m_stop_async_worker()

    def test_the_previews_start_at_a_rate_that_was_refused_before(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The start takes the new rate over first; the previews must not get the old one."""
        node = self.m_make()
        refusal = ServiceResult.s_Err("busy", data=False)
        try:
            assert node.m_load_engine().m_is_ok()
            with monkeypatch.context() as patch:
                patch.setattr(DenoiseInferenceWorker, "m_stop", lambda _worker: refusal)
                assert node.m_set_sample_rate(44100).m_is_err()
            rates: list[int] = []
            monkeypatch.setattr(
                DenoisePreviewCopies, "m_start", lambda _copies, rate: rates.append(rate) is None
            )
            assert node.m_start_async_worker().m_is_ok()
            assert rates == [44100]
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_preview_works_again_after_audio_restarts(self) -> None:
        """The graph keeps its preview copy, so the node has to start it again."""
        node = self.m_make()
        preview: Any = None
        try:
            assert node.m_start_async_worker().m_is_ok()
            preview = node.m_create_audition_clone()
            assert self.m_hears_clean_voice(preview)
            assert preview.m_stop_async_worker().m_is_ok()  # the graph stops its copies first
            assert node.m_stop_async_worker().m_is_ok()
            assert node.m_start_async_worker().m_is_ok()
            assert self.m_hears_clean_voice(preview)
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_a_preview_copy_that_does_not_stop_is_logged(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Its thread and model stay, so the log has to say why; every copy is still asked."""
        node = self.m_make()
        refusal = ServiceResult.s_Err("still busy", data=False)
        sink = RecordingDspLogSink()
        try:
            assert node.m_start_async_worker().m_is_ok()
            preview = node.m_create_audition_clone()
            DspLog.s_InstallSink(sink)
            with monkeypatch.context() as patch:
                patch.setattr(preview, "m_stop_async_worker", lambda: refusal)
                assert node.m_stop_async_worker().m_is_ok()
            messages = [entry[2] for entry in sink.m_entries]
            assert "still busy" in messages
            assert DenoiseConstants.MSG_PREVIEWS_NOT_STOPPED in messages
            assert not node.m_create_audition_clone().m_is_async_worker_running()
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            node.m_stop_async_worker()

    def test_audio_thread_starts_no_thread_and_builds_no_node(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Asking for a preview and its first blocks only hand work to threads that wait."""
        node = self.m_make()
        try:
            assert node.m_start_async_worker().m_is_ok()
            caller = threading.current_thread()
            done: list[str] = []
            start = threading.Thread.start

            def Watched_Start(thread: threading.Thread) -> None:
                """Record a thread started by the calling thread."""
                try:
                    if threading.current_thread() is caller:
                        done.append(f"thread {thread.name}")
                    start(thread)
                except Exception:
                    raise
                finally:
                    pass

            def Watched_Init(*_args: object, **_kwargs: object) -> None:
                """Record a node being built."""
                try:
                    done.append("node")
                    raise RuntimeError("built on the audio thread")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(threading.Thread, "start", Watched_Start)
            monkeypatch.setattr(DenoiseInferenceWorker, "__init__", Watched_Init)
            monkeypatch.setattr(DenoiseNode, "__init__", Watched_Init)
            previews = [node.m_create_audition_clone(), node.m_create_audition_clone()]
            assert previews[0] is not previews[1]
            for part in (node, *previews):
                part.m_process(DenoiseHarness.s_Tone(0.01))
            assert done == []
            monkeypatch.undo()
            assert self.m_hears_clean_voice(node) and self.m_hears_clean_voice(previews[0])
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_audio_starting_as_the_engine_loads_starts_the_worker(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The start may fall between the loader's look at the audio and its "ready"."""
        racers: list[threading.Thread] = []
        before = set(threading.enumerate())

        def Racing_Setattr(switch: DenoiseEngineSwitch, name: str, value: object) -> bool:
            """Start audio from another thread just before "ready" is stored."""
            try:
                if name == "_DenoiseEngineSwitch__m_ready" and value is True and not racers:
                    racers.append(threading.Thread(target=node.m_start_async_worker))
                    racers[0].start()
                    racers[0].join(0.3)
                object.__setattr__(switch, name, value)
                return True
            except Exception:
                raise
            finally:
                pass

        monkeypatch.setattr(DenoiseEngineSwitch, "__setattr__", Racing_Setattr)
        parts = DenoiseHarness.s_Parts(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
        node = DenoiseNode(**parts)
        try:
            assert node.m_load_engine().m_is_ok()
            racers[0].join(TIMEOUT_S)
            names = [thread.name for thread in set(threading.enumerate()) - before]
            assert DenoiseConstants.WORKER_THREAD_NAME in names
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()
