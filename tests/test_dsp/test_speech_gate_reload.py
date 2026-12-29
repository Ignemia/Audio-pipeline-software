"""A downloaded model is swapped in on the DSP thread without building it there."""

import numpy as np
import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    ResonantCnnRunner,
    SpeechGateNode,
    VadBackendId,
    VadRunnerFactory,
)
from src.dsp_nodes.speech_gate.prepared_detector_runner import PreparedDetectorRunner
from tests.support.fake_onnx_session_host import FakeOnnxSessionHost
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

SILERO = K.BACKEND_SILERO


class TestSpeechGateReload:
    """Prepare builds off the DSP thread; reload only installs and reports the outcome."""

    @staticmethod
    def c_Node(node_id: str = "speech_gate") -> SpeechGateNode:
        """Unpinned inline node (its runner comes from the factory)."""
        try:
            return SpeechGateNode(node_id=node_id, sample_rate=K.RATE)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CountBuilds(monkeypatch: pytest.MonkeyPatch, runner: object) -> list[int]:
        """Make the factory return runner and count its calls."""
        try:
            builds: list[int] = []

            def fake_factory(*_args: object) -> object:
                """Count the builds."""
                builds.append(1)
                return runner

            monkeypatch.setattr(
                VadRunnerFactory, "s_CreateWithFallback", staticmethod(fake_factory)
            )
            return builds
        except Exception:
            raise
        finally:
            pass

    def test_reload_installs_the_prepared_runner_without_building_again(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The factory runs in prepare only; the DSP-side swap never builds."""
        try:
            self.c_CountBuilds(monkeypatch, HeuristicVadRunner())
            node = self.c_Node()  # on the built-in detector, as before a download
            downloaded = ScriptedVadRunner(H.s_Flat(100, 0.9))  # stands where Silero stands
            builds = self.c_CountBuilds(monkeypatch, downloaded)
            prepared = node.m_prepare_vad_model(SILERO)
            assert prepared is not None and builds == [1]
            assert node.m_reload_vad_model(prepared).m_is_ok()
            assert node.m_reload_vad_model(None).m_is_err()
            assert builds == [1]
            H.s_Run(node, H.s_Tone(0.2))
            assert downloaded.m_calls > 0
            assert node.m_get_vad_status().m_backend == SILERO
        except Exception:
            raise
        finally:
            pass

    def test_stale_preparation_keeps_the_current_runner(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Settings changed between prepare and swap: nothing is built or installed."""
        try:
            builds = self.c_CountBuilds(monkeypatch, HeuristicVadRunner())
            node = self.c_Node()
            prepared = node.m_prepare_vad_model(SILERO)
            assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_HEURISTIC).m_is_ok()
            builds.clear()
            stale = node.m_reload_vad_model(prepared)
            assert stale.m_is_err() and "settings changed" in stale.m_get_message()
            assert builds == []
        except Exception:
            raise
        finally:
            pass

    def test_other_backends_and_pinned_runners_are_left_alone(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A heuristic node or an injected runner is not touched by a Silero download."""
        try:
            heuristic = self.c_Node()
            assert heuristic.m_set_parameter(K.KEY_BACKEND, K.BACKEND_HEURISTIC).m_is_ok()
            pinned = H.s_Make(ScriptedVadRunner(H.s_Flat(10, 0.9)))
            builds = self.c_CountBuilds(monkeypatch, HeuristicVadRunner())
            assert heuristic.m_prepare_vad_model(SILERO) is None
            assert pinned.m_prepare_vad_model(SILERO) is None
            assert builds == []
        except Exception:
            raise
        finally:
            pass

    def test_already_running_detector_is_not_reinstalled(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A node already running the requested, ready backend is not reset by a reload."""
        try:
            running = ScriptedVadRunner(H.s_Flat(100, 0.9))
            builds = self.c_CountBuilds(monkeypatch, running)
            node = self.c_Node()
            H.s_Run(node, H.s_Tone(0.2))
            position = running.m_index
            builds.clear()
            prepared = node.m_prepare_vad_model(SILERO)
            assert isinstance(prepared, PreparedDetectorRunner) and prepared.m_runner is None
            assert node.m_reload_vad_model(prepared).m_is_ok()
            assert builds == [] and position > 0 and running.m_index == position
        except Exception:
            raise
        finally:
            pass

    def test_pipeline_reports_unused_model_and_failed_load(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No Silero node -> 'not used yet'; a fallback detector -> ERROR, never 'loaded'."""
        try:
            graph = AudioGraphService()
            pipe = AudioPipelineService(graph_service=graph)
            empty = pipe.m_reload_voice_models(pipe.m_prepare_voice_models(SILERO))
            assert empty.m_is_err() and "no speech gate uses it" in empty.m_get_message()
            self.c_CountBuilds(monkeypatch, HeuristicVadRunner())
            assert graph.m_register_node(self.c_Node()).m_is_ok()
            failed = pipe.m_reload_voice_models(pipe.m_prepare_voice_models(SILERO))
            assert failed.m_is_err() and "onnxruntime" in failed.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_unwired_node_forgets_its_decision(self) -> None:
        """After a release the frozen FSM cannot re-press the key when wired back in silence."""
        try:
            probs = np.concatenate([H.s_Flat(200, 0.95), H.s_Flat(400, 0.0)])
            node = H.s_Make(
                ScriptedVadRunner(probs),
                {
                    K.KEY_PRESET: K.PRESET_CUSTOM,
                    K.KEY_ONSET: 0.0,
                    K.KEY_HANGOVER: 0.0,
                    K.KEY_MIN_HOLD: 0.0,
                    K.KEY_SMOOTH: 0.0,
                    K.KEY_LOOKAHEAD: 40,
                },
            )
            H.s_Run(node, H.s_Tone(1.0))
            assert node.m_get_vad_snapshot().m_active is True
            node.m_release_vad(node.m_get_vad_snapshot().m_reason)
            pending: list = []
            node.m_consume_vad_events(pending, 64)
            H.s_Run(node, np.zeros(K.BLOCK * 4, dtype=np.float32))
            pending.clear()
            node.m_consume_vad_events(pending, 64)
            assert [e.m_active for e in pending] == []
        except Exception:
            raise
        finally:
            pass

    def test_rejected_runner_keeps_the_working_one(self) -> None:
        """A runner the worker cannot configure (hop 0) never replaces the running detector."""
        try:
            node = self.c_Node()
            assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_HEURISTIC).m_is_ok()
            broken = ScriptedVadRunner(H.s_Flat(10, 0.9), hop_samples=0)
            prepared = PreparedDetectorRunner(VadBackendId.HEURISTIC, "", broken)
            refused = node.m_reload_vad_model(prepared)
            assert refused.m_is_err() and "take over" in refused.m_get_message()
            out = H.s_Run(node, H.s_Tone(0.2))
            assert np.isfinite(out).all() and broken.m_calls == 0
            assert node.m_get_vad_status().m_backend == "heuristic"
            again = node.m_prepare_vad_model(K.BACKEND_HEURISTIC)
            assert node.m_reload_vad_model(again).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_cached_solo_clone_gets_the_downloaded_detector_too(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-034: a clone made before the download uses the same detector as the main node."""
        try:
            self.c_CountBuilds(monkeypatch, HeuristicVadRunner())
            graph = AudioGraphService()
            node = self.c_Node()
            assert graph.m_register_node(node).m_is_ok()
            pipe = AudioPipelineService(graph_service=graph)
            clone = pipe.m_get_shadow_pool().m_get_current().m_resolve_shadow_node(node)
            assert isinstance(clone, SpeechGateNode)
            made: list[ResonantCnnRunner] = []

            def ready_runner(*_args: object) -> ResonantCnnRunner:
                """Return a new, loaded detector for every build."""
                runner = ResonantCnnRunner(FakeOnnxSessionHost())
                assert runner.m_load(__file__).m_is_ok()
                made.append(runner)
                return runner

            monkeypatch.setattr(
                VadRunnerFactory, "s_CreateWithFallback", staticmethod(ready_runner)
            )
            pipe.m_reload_voice_models(pipe.m_prepare_voice_models(SILERO))
            assert len(made) == 2
            same = pipe.m_get_shadow_pool().m_get_current().m_resolve_shadow_node(node)
            assert same is clone
            H.s_Run(clone, H.s_Tone(0.1))
            H.s_Run(node, H.s_Tone(0.1))
            backends = {n.m_get_vad_status().m_backend for n in (node, clone)}
            assert len(backends) == 1 and "heuristic" not in backends
        except Exception:
            raise
        finally:
            pass

    def test_saved_backend_without_its_model_does_not_block_later_edits(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-039: the saved choice is kept with a fallback; picking a missing one still fails."""
        try:
            monkeypatch.setattr(
                ResonantCnnRunner,
                "m_load",
                lambda *_args: ServiceResult.s_Err("model file not found", StatusCode.ERROR),
            )
            node = self.c_Node()
            batch: dict[str, object] = {K.KEY_BACKEND: K.BACKEND_RESONANT, K.KEY_HANGOVER: 400.0}
            assert node.m_apply_parameter_batch(batch, enabled=False).m_is_err()
            assert node.m_restore_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_ok()
            assert node.m_apply_parameter_batch(batch, enabled=False).m_is_ok()
            assert node.m_get_parameter(K.KEY_HANGOVER).m_get_data() == 400.0
            assert not node.m_is_enabled()
            assert node.m_get_vad_status().m_backend != K.BACKEND_RESONANT
            clone = node.m_create_audition_clone()
            assert clone.m_get_parameter(K.KEY_HANGOVER).m_get_data() == 400.0
        except Exception:
            raise
        finally:
            pass

    def test_saved_backend_is_restored_in_any_letter_case(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-043: the normalized name is stored, so settings and running config agree."""
        try:
            monkeypatch.setattr(
                ResonantCnnRunner,
                "m_load",
                lambda *_args: ServiceResult.s_Err("model file not found", StatusCode.ERROR),
            )
            node = self.c_Node()
            assert node.m_restore_parameter(K.KEY_BACKEND, "Resonant_CNN").m_is_ok()
            assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == K.BACKEND_RESONANT
            assert node.m_prepare_vad_model(K.BACKEND_RESONANT) is not None
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("download_works", [True, False])
    def test_download_replaces_the_fallback_of_a_missing_resonant_model(
        self, monkeypatch: pytest.MonkeyPatch, download_works: bool
    ) -> None:
        """KD-042: Silero takes over from the heuristic detector while ResonantVAD is missing."""
        try:
            real_create = VadRunnerFactory.s_Create
            installed = [False]

            def fake_create(backend: VadBackendId, path: str) -> ServiceResult:
                """Only the heuristic one, plus Silero once it is installed."""
                if backend == VadBackendId.SILERO_ONNX and installed[0]:
                    runner = ScriptedVadRunner(np.zeros(1))
                    monkeypatch.setattr(runner, "m_get_backend_id", lambda: backend)
                    return ServiceResult.s_Ok(runner)
                if backend == VadBackendId.HEURISTIC:
                    return real_create(backend, path)
                return ServiceResult.s_Err("model file not found", StatusCode.ERROR)

            monkeypatch.setattr(VadRunnerFactory, "s_Create", staticmethod(fake_create))
            node = self.c_Node()
            assert node.m_restore_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_ok()
            H.s_Run(node, H.s_Tone(0.1))
            assert node.m_get_vad_status().m_backend == "heuristic"
            installed[0] = download_works
            reloaded = node.m_reload_vad_model(node.m_prepare_vad_model(SILERO))
            assert reloaded.m_is_ok() is download_works
            H.s_Run(node, H.s_Tone(0.1))
            expected = SILERO if download_works else "heuristic"
            assert node.m_get_vad_status().m_backend == expected
            assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == K.BACKEND_RESONANT
        except Exception:
            raise
        finally:
            pass

    def test_cancel_and_rollback_return_to_a_saved_missing_backend(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-046: after previewing another detector the saved choice is accepted again."""
        try:
            monkeypatch.setattr(
                ResonantCnnRunner,
                "m_load",
                lambda *_args: ServiceResult.s_Err("model file not found", StatusCode.ERROR),
            )
            node = self.c_Node()
            assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_err()
            assert node.m_restore_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_ok()
            saved = node.m_get_all_parameters()
            preview: dict[str, object] = {**saved, K.KEY_BACKEND: "heuristic"}
            assert node.m_apply_parameter_batch(preview).m_is_ok()
            assert node.m_apply_parameter_batch(saved).m_is_ok()
            assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == K.BACKEND_RESONANT
            assert node.m_apply_parameter_batch(preview).m_is_ok()
            mode = node.m_get_config_mode()
            assert node.m_restore_parameter_snapshot(saved, enabled=True, mode=mode).m_is_ok()
            assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == K.BACKEND_RESONANT
            assert node.m_clear_parameters()
            assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_err()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("backend", [SILERO, K.BACKEND_RESONANT])
    def test_model_path_that_does_not_load_keeps_the_running_detector(
        self, monkeypatch: pytest.MonkeyPatch, backend: str
    ) -> None:
        """An edit is refused, a saved value stays with a stand-in, and a clone copies both."""
        try:
            monkeypatch.setattr(VadRunnerFactory, "s_Create", staticmethod(self.c_CreateByPath))
            node = self.c_Node()
            assert node.m_set_parameter(K.KEY_BACKEND, backend).m_is_ok()
            refused = node.m_set_parameter(K.KEY_MODEL_PATH, "missing.onnx")
            assert refused.m_is_err() and "not found" in refused.m_get_message()
            assert node.m_get_parameter(K.KEY_MODEL_PATH).m_get_data() == ""
            H.s_Run(node, H.s_Tone(0.1))
            assert node.m_get_vad_status().m_backend == SILERO  # the scripted one, still running
            assert node.m_restore_parameter(K.KEY_MODEL_PATH, "missing.onnx").m_is_ok()
            assert node.m_get_parameter(K.KEY_MODEL_PATH).m_get_data() == "missing.onnx"
            clone = node.m_create_audition_clone()
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
            assert node.m_set_parameter(K.KEY_MODEL_PATH, "").m_is_ok()
            assert node.m_set_parameter(K.KEY_MODEL_PATH, "missing.onnx").m_is_ok()  # Cancel
        except Exception:
            raise
        finally:
            pass

    def test_a_model_path_counts_for_its_own_detector_only(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both keys change together in a batch; a lone backend edit leaves the other's file."""
        try:
            monkeypatch.setattr(VadRunnerFactory, "s_Create", staticmethod(self.c_CreateByPath))
            own_file = f"{K.BACKEND_RESONANT}.onnx"
            for keys in ((K.KEY_BACKEND, K.KEY_MODEL_PATH), (K.KEY_MODEL_PATH, K.KEY_BACKEND)):
                node = self.c_Node()
                values = {K.KEY_BACKEND: K.BACKEND_RESONANT, K.KEY_MODEL_PATH: own_file}
                both: dict[str, object] = {key: values[key] for key in keys}
                assert node.m_apply_parameter_batch(both).m_is_ok(), keys
                assert node.m_get_parameter(K.KEY_MODEL_PATH).m_get_data() == own_file
                assert node.m_set_parameter(K.KEY_BACKEND, SILERO).m_is_ok()
                H.s_Run(node, H.s_Tone(0.1))
                assert node.m_get_vad_status().m_backend == SILERO  # not the heuristic one
                bad: dict[str, object] = {**both, K.KEY_MODEL_PATH: "missing.onnx"}
                assert node.m_apply_parameter_batch(bad, enabled=False).m_is_err()
                assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == SILERO
                assert node.m_is_enabled()
            started = VadRunnerFactory.s_CreateWithFallback(VadBackendId.SILERO_ONNX, own_file)
            assert started.m_get_backend_id() == VadBackendId.SILERO_ONNX  # at the next start too
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CreateByPath(backend: VadBackendId, path: str) -> ServiceResult:
        """Scripted factory: every default model is there, and so is a file named after it."""
        try:
            if backend == VadBackendId.HEURISTIC:
                return ServiceResult.s_Ok(HeuristicVadRunner())
            if path in ("", f"{backend.value}.onnx"):
                return ServiceResult.s_Ok(ScriptedVadRunner(H.s_Flat(100, 0.9)))
            return ServiceResult.s_Err(f"model file not found: {path}", StatusCode.ERROR)
        except Exception:
            raise
        finally:
            pass

    def test_cancel_returns_to_any_detector_used_since_loading(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-050: also the default Silero without its model, and over several previews."""
        try:
            real_create = VadRunnerFactory.s_Create

            def fake_create(backend: VadBackendId, path: str) -> ServiceResult:
                """Only the built-in detector is available."""
                if backend == VadBackendId.HEURISTIC:
                    return real_create(backend, path)
                return ServiceResult.s_Err("model file not found", StatusCode.ERROR)

            monkeypatch.setattr(VadRunnerFactory, "s_Create", staticmethod(fake_create))
            for reload_settings in (False, True):
                node = self.c_Node()
                if reload_settings:
                    assert node.m_clear_parameters()
                saved = node.m_get_all_parameters()
                assert saved[K.KEY_BACKEND] == SILERO
                for _ in range(2):
                    preview: dict[str, object] = {**saved, K.KEY_BACKEND: "heuristic"}
                    assert node.m_apply_parameter_batch(preview).m_is_ok()
                    assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_RESONANT).m_is_err()
                    assert node.m_apply_parameter_batch(saved).m_is_ok()
                later: dict[str, object] = {**saved, K.KEY_HANGOVER: 300.0}
                assert node.m_apply_parameter_batch(later, enabled=False).m_is_ok()
                H.s_Run(node, H.s_Tone(0.1))
                assert node.m_get_parameter(K.KEY_BACKEND).m_get_data() == SILERO
        except Exception:
            raise
        finally:
            pass
