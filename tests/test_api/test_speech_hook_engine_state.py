"""The speech gate hook while the engine starts and while a DSP worker is stuck."""

import threading
from pathlib import Path

import pytest

from src.app import SpeechGateApiWiring
from src.audio import AudioEngineStatus, LoopbackTarget
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from tests.support.engine_stack import EngineStack
from tests.support.fake_voice_activity_source import FakeVoiceActivitySource
from tests.support.vad_hook_test_helpers import VadHookTestHelpers


class TestSpeechHookEngineState:
    """What the hook reports depends on the state of the engine."""

    def test_push_to_talk_is_released_while_the_worker_is_still_stuck(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-026: the hook releases a held key at once, without waiting for the stuck block."""
        try:
            gate = threading.Event()
            stack = EngineStack.s_StartGated(tmp_path, monkeypatch, gate)
            source = FakeVoiceActivitySource()
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            monkeypatch.setattr(pipeline, "m_get_voice_activity_sources", lambda: [source])
            hook = SpeechGateApiWiring.s_BuildHook(pipeline, stack.m_engine)
            try:
                channel = VadHookTestHelpers.s_Open(hook)
                source.m_push_edge(True)
                assert hook.m_poll_once() == 1
                VadHookTestHelpers.s_Drain(channel)
                assert stack.m_engine.m_stop().m_is_err()
                assert hook.m_poll_once() == 1
                frame = VadHookTestHelpers.s_Payloads(VadHookTestHelpers.s_Drain(channel))[0]
                assert frame["active"] is False
            finally:
                gate.set()
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_speech_sources_are_live_while_the_engine_starts(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-037: a loopback device that opens slowly does not hide the speech gate."""
        try:
            engine = EngineStack(tmp_path).m_engine
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            source = FakeVoiceActivitySource()
            monkeypatch.setattr(pipeline, "m_get_voice_activity_sources", lambda: [source])
            seen: list[tuple[AudioEngineStatus, int]] = []

            def open_loopback(*_args: object) -> ServiceResult[bool]:
                """Note what the hook sees while the engine waits for the device."""
                live = SpeechGateApiWiring.s_GetLiveSources(pipeline, engine)
                seen.append((engine.m_get_status(), len(live)))
                return ServiceResult.s_Ok(True)

            monkeypatch.setattr(
                engine.m_get_loopback_service(), "m_start_capture", open_loopback
            )
            assert engine.m_set_loopback_target(LoopbackTarget("", True)).m_is_ok()
            try:
                assert engine.m_start().m_is_ok()
                assert seen == [(AudioEngineStatus.STARTING, 1)]
            finally:
                assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
