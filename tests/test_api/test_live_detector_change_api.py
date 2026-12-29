"""Another speech detector while audio runs: the audio thread neither loads it nor waits."""

import threading
from http import HTTPStatus
from pathlib import Path

import numpy as np
import pytest

from src.api import ApiResponseKeys
from src.audio import AudioEngineConstants
from src.dsp_core import NodeIds, ServiceResult
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    SpeechGateConstants,
    SpeechGateNode,
    VadInferenceWorker,
    VadRunnerFactory,
)
from tests.support.api_harness import ApiHarness
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as Keys
from tests.support.thread_spy import ThreadSpy

NODE_PATH = f"/api/nodes/{NodeIds.SPEECH_GATE}"


class TestLiveDetectorChangeApi:
    """The routes a browser uses, with the audio engine running on its fake devices."""

    def test_an_edit_and_a_settings_file_load_on_the_request_thread(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both ways to another detector: the node's own route and a replaced document."""
        loads: list[str] = []

        def load(*_args: object) -> ScriptedVadRunner:
            """Note which thread loads a detector."""
            loads.append(threading.current_thread().name)
            return ScriptedVadRunner(np.full(1, 0.9))

        def create(*_args: object) -> ServiceResult:
            """The same, for the caller that wants to know what went wrong."""
            return ServiceResult.s_Ok(load())

        waits = ThreadSpy()
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            monkeypatch.setattr(VadRunnerFactory, "m_create_with_fallback", staticmethod(load))
            monkeypatch.setattr(VadRunnerFactory, "m_create", staticmethod(create))
            waits.m_install(monkeypatch, VadInferenceWorker, "m_stop")
            assert h.m_engine.m_start().m_is_ok()
            _, answer = h.m_request_json("GET", "/api/settings")
            with_silero = answer["data"][ApiResponseKeys.SETTINGS]
            loads.clear()
            waits.m_thread_names.clear()

            code, answer = h.m_request_json(
                "PUT", NODE_PATH, {"params": {Keys.KEY_BACKEND: Keys.BACKEND_HEURISTIC}}
            )
            assert code == HTTPStatus.OK
            assert answer["data"]["params"][Keys.KEY_BACKEND] == Keys.BACKEND_HEURISTIC
            edited = len(loads)
            code, _ = h.m_request_json("PUT", "/api/settings", {"settings": with_silero})
            assert code == HTTPStatus.OK
            _, answer = h.m_request_json("GET", NODE_PATH)
            assert answer["data"]["params"][Keys.KEY_BACKEND] == Keys.BACKEND_SILERO

            assert len(loads) > edited > 0
            audio_thread = AudioEngineConstants.WORKER_THREAD_NAME
            assert audio_thread not in loads and audio_thread not in waits.m_thread_names
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_the_page_says_why_the_chosen_detector_did_not_load(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """FUNC-R5-01: a detector that refuses to load, with the reason of its loader."""
        refusal = ServiceResult.s_Err("scripted reason", data=False)
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            monkeypatch.setattr(HeuristicVadRunner, "m_load", lambda _runner: refusal)
            code, answer = h.m_request_json(
                "PUT", NODE_PATH, {"params": {Keys.KEY_BACKEND: Keys.BACKEND_HEURISTIC}}
            )
            assert code == HTTPStatus.BAD_REQUEST
            assert answer["message"] == f"{SpeechGateConstants.MSG_DETECTOR_KEPT}: scripted reason"
            _, answer = h.m_request_json("GET", NODE_PATH)
            assert answer["data"]["params"][Keys.KEY_BACKEND] == Keys.BACKEND_SILERO
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_the_page_says_that_a_detector_was_not_loaded_ahead(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """FUNC-R5-01: back to a detector used before, while sound runs and none is in stock."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            code, _ = h.m_request_json(
                "PUT", NODE_PATH, {"params": {Keys.KEY_BACKEND: Keys.BACKEND_HEURISTIC}}
            )
            assert code == HTTPStatus.OK
            monkeypatch.setattr(SpeechGateNode, "m_prepare_vad_change", lambda *_args: True)
            code, answer = h.m_request_json(
                "PUT", NODE_PATH, {"params": {Keys.KEY_BACKEND: Keys.BACKEND_SILERO}}
            )
            assert code == HTTPStatus.BAD_REQUEST
            assert answer["message"] == SpeechGateConstants.MSG_NOT_LOADED_AHEAD
        except Exception:
            raise
        finally:
            h.m_shutdown()
