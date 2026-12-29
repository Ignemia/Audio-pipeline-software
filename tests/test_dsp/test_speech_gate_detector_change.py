"""A running speech gate takes another detector, or starts over, without waiting for it."""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetId, ModelAssetLocator
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    SpeechGateConstants,
    SpeechGateNode,
    VadBackendId,
    VadInferenceWorker,
    VadModelRunner,
    VadRunnerFactory,
)
from tests.support.blocking_vad_runner import BlockingVadRunner
from tests.support.required_model_file import RequiredModelFile
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as Harness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as Keys

WAIT_S = 10.0


class TestSpeechGateDetectorChange:
    """The test plays the audio thread; the inference thread is real."""

    @staticmethod
    def c_Node(monkeypatch: pytest.MonkeyPatch, runner: VadModelRunner) -> SpeechGateNode:
        """A gate whose own detector is runner; audio does not run yet."""
        try:
            with monkeypatch.context() as patched:
                patched.setattr(VadRunnerFactory, "m_create_with_fallback", lambda *_args: runner)
                return SpeechGateNode(sample_rate=Keys.RATE)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PlayUntil(node: SpeechGateNode, is_done: Callable[[], bool]) -> bool:
        """Play at about real-time speed until is_done, or give up."""
        try:
            deadline = time.monotonic() + WAIT_S
            while not is_done() and time.monotonic() < deadline:
                Harness.s_Run(node, Harness.s_Tone(0.01))
                time.sleep(0.005)
            return is_done()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_NeverJoin(patched: pytest.MonkeyPatch) -> list[str]:
        """Note every wait for the inference thread and refuse it."""
        try:
            waits: list[str] = []

            def refuse(_worker: VadInferenceWorker) -> ServiceResult[bool]:
                """Stand where the join stands."""
                waits.append("join")
                return ServiceResult.s_Err("not here", StatusCode.ERROR, False)

            patched.setattr(VadInferenceWorker, "m_stop", refuse)
            return waits
        except Exception:
            raise
        finally:
            pass

    def test_a_busy_detector_is_replaced_without_waiting_for_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The change is accepted while a hop hangs; the thread takes it over after that hop."""
        busy = BlockingVadRunner()
        fresh = ScriptedVadRunner(Harness.s_Flat(1000, 0.95), Keys.HOP_20MS)
        node = self.c_Node(monkeypatch, busy)
        try:
            assert node.m_start_async_worker().m_is_ok()
            assert self.c_PlayUntil(node, busy.m_entered.is_set)
            monkeypatch.setattr(
                VadRunnerFactory, "m_create", staticmethod(lambda *_args: ServiceResult.s_Ok(fresh))
            )
            with monkeypatch.context() as patched:
                waits = self.c_NeverJoin(patched)
                wanted: dict[str, object] = {Keys.KEY_BACKEND: Keys.BACKEND_HEURISTIC}
                assert node.m_prepare_vad_change(wanted)
                assert node.m_apply_parameter_batch(wanted).m_is_ok()
                assert waits == []
            Harness.s_Run(node, Harness.s_Tone(0.05))
            assert busy.m_hops == 0 and fresh.m_calls == 0
            busy.m_open.set()
            assert self.c_PlayUntil(node, lambda: fresh.m_calls > 20)
            assert busy.m_hops == 1  # nothing but the hop it was in
            assert self.c_PlayUntil(node, lambda: bool(Harness.s_Metric(node, "speech_active")))
        except Exception:
            raise
        finally:
            busy.m_open.set()
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_change_that_was_not_loaded_before_keeps_the_running_detector(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nothing is loaded while audio runs; the edit is refused and changes nothing."""
        running = ScriptedVadRunner(Harness.s_Flat(5000, 0.95), Keys.HOP_20MS)
        node = self.c_Node(monkeypatch, running)
        loads: list[object] = []
        try:
            for name in ("m_create", "m_create_with_fallback"):
                monkeypatch.setattr(VadRunnerFactory, name, staticmethod(loads.append))
            assert node.m_start_async_worker().m_is_ok()
            refused = node.m_set_parameter(Keys.KEY_BACKEND, Keys.BACKEND_HEURISTIC)
            assert refused.m_is_err() and "not loaded" in refused.m_get_message()
            assert loads == []
            assert node.m_parameters[Keys.KEY_BACKEND] == Keys.BACKEND_SILERO
            assert self.c_PlayUntil(node, lambda: running.m_calls > 5)
        except Exception:
            raise
        finally:
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_solo_copy_that_missed_a_change_takes_the_detector_at_the_next_one(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The copy is built between loading and storing the change, so nothing is loaded for it."""
        node = self.c_Node(monkeypatch, ScriptedVadRunner(Harness.s_Flat(1000, 0.95)))
        copies: list[SpeechGateNode] = []
        try:
            assert node.m_start_async_worker().m_is_ok()
            wanted: dict[str, object] = {Keys.KEY_BACKEND: Keys.BACKEND_HEURISTIC}
            assert node.m_prepare_vad_change(wanted)
            own = ScriptedVadRunner(Harness.s_Flat(1000, 0.95))
            with monkeypatch.context() as patched:
                patched.setattr(VadRunnerFactory, "m_create_with_fallback", lambda *_args: own)
                clone = node.m_create_audition_clone()
                assert isinstance(clone, SpeechGateNode)
                copies.append(clone)
            assert copies[0].m_start_async_worker().m_is_ok()
            assert node.m_apply_parameter_batch(wanted).m_is_ok()
            copies[0].m_sync_from(node)
            assert not copies[0].m_get_vad_status().m_model_loaded
            later: dict[str, object] = {Keys.KEY_HANGOVER: 400.0}
            assert node.m_prepare_vad_change(later)
            assert node.m_apply_parameter_batch(later).m_is_ok()
            assert copies[0].m_sync_from(node)
            assert copies[0].m_get_vad_status().m_model_loaded
        except Exception:
            raise
        finally:
            for built in copies:
                assert built.m_stop_async_worker().m_is_ok()
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_missing_model_gets_its_stand_in_and_is_loaded_after_the_download(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A saved choice without its file runs the built-in detector; a retry loads the file."""
        node = self.c_Node(monkeypatch, HeuristicVadRunner())
        is_there = [False]
        real_create = VadRunnerFactory().m_create

        def create(backend: VadBackendId, path: str) -> ServiceResult:
            """The built-in detector always, Silero once its file is there."""
            if backend == VadBackendId.HEURISTIC:
                return real_create(backend, path)
            if not is_there[0]:
                return ServiceResult.s_Err("model file not found", StatusCode.ERROR)
            return ServiceResult.s_Ok(ScriptedVadRunner(Harness.s_Flat(1000, 0.95), Keys.HOP_20MS))

        silero: dict[str, object] = {Keys.KEY_BACKEND: Keys.BACKEND_SILERO}
        try:
            monkeypatch.setattr(VadRunnerFactory, "m_create", staticmethod(create))
            assert node.m_set_parameter(Keys.KEY_BACKEND, Keys.BACKEND_HEURISTIC).m_is_ok()
            assert node.m_start_async_worker().m_is_ok()
            assert not node.m_prepare_vad_change(silero, from_defaults=True)  # no file yet
            assert node.m_restore_parameter(Keys.KEY_BACKEND, Keys.BACKEND_SILERO).m_is_ok()
            Harness.s_Run(node, Harness.s_Tone(0.01))
            assert node.m_get_vad_status().m_backend == HeuristicVadRunner.BACKEND_ID.value
            is_there[0] = True
            prepared = node.m_prepare_vad_model(Keys.BACKEND_SILERO)
            assert node.m_reload_vad_model(prepared).m_is_ok()
            Harness.s_Run(node, Harness.s_Tone(0.01))
            assert node.m_get_vad_status().m_backend == Keys.BACKEND_SILERO
        except Exception:
            raise
        finally:
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_reset_of_a_running_gate_starts_over_without_waiting(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The thread rewinds its detector itself and the old decisions do not count."""
        runner = ScriptedVadRunner(
            np.concatenate([Harness.s_Flat(5, 0.0), Harness.s_Flat(2000, 0.95)])
        )
        node = Harness.s_Make(runner)
        try:
            assert node.m_start_async_worker().m_is_ok()
            Harness.s_Run(node, Harness.s_Tone(0.01))
            assert self.c_PlayUntil(node, lambda: Harness.s_Metric(node, "speech_active"))
            with monkeypatch.context() as patched:
                waits = self.c_NeverJoin(patched)
                assert node.m_reset()
                assert waits == []
            before = runner.m_calls
            node.m_process(Harness.s_Tone(0.0027))
            assert Harness.s_Metric(node, Keys.TEL_WARMUP) == Keys.WARMUP_HOPS
            assert self.c_PlayUntil(node, lambda: runner.m_calls >= before + 3)
            assert runner.m_index < before  # rewound
        except Exception:
            raise
        finally:
            assert node.m_stop_async_worker().m_is_ok()

    @pytest.mark.parametrize("is_threaded", [False, True])
    def test_a_wrong_model_path_keeps_the_running_silero(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, is_threaded: bool
    ) -> None:
        """An edit is refused and a saved path is kept; neither brings the simple detector."""
        node = SpeechGateNode(sample_rate=Keys.RATE)
        try:
            RequiredModelFile.s_Path(ModelAssetId.SILERO)
            Harness.s_Run(node, Harness.s_Tone(0.1))
            assert node.m_get_vad_status().m_backend == Keys.BACKEND_SILERO
            if is_threaded:
                assert node.m_start_async_worker().m_is_ok()
            gone = str(tmp_path / "gone.onnx")  # the default model cannot stand in either
            monkeypatch.setattr(ModelAssetLocator, "s_PathFor", staticmethod(lambda _spec: gone))
            wrong: dict[str, object] = {Keys.KEY_MODEL_PATH: "missing.onnx"}
            assert not node.m_prepare_vad_change(wrong)  # it says that it did not load
            refused = node.m_apply_parameter_batch(wrong)
            assert refused.m_is_err()
            assert SpeechGateConstants.MSG_DETECTOR_KEPT in refused.m_get_message()
            assert "missing.onnx" in refused.m_get_message()
            assert node.m_parameters[Keys.KEY_MODEL_PATH] == ""
            assert node.m_restore_parameter(Keys.KEY_MODEL_PATH, "missing.onnx").m_is_ok()
            Harness.s_Run(node, Harness.s_Tone(0.1))
            assert node.m_get_vad_status().m_backend == Keys.BACKEND_SILERO
            started = SpeechGateNode(sample_rate=Keys.RATE)
            Harness.s_Run(started, Harness.s_Tone(0.1))
            assert started.m_get_vad_status().m_backend == Keys.BACKEND_HEURISTIC
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()
