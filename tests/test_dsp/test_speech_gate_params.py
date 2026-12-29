"""SpeechGateNode parameters: domains, sensitivity macro, presets, geometry, sample rate."""

import numpy as np
import pytest

from src.dsp_core import StatusCode
from src.dsp_nodes.speech_gate import (
    DetectorRunnerHost,
    SpeechDecisionEngine,
    SpeechGateConstants,
    SpeechGateNode,
    SpeechGateParameterConfig,
    SpeechGatePresetCatalog,
)
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateParams:
    """Validate-then-commit, ranges, macro mapping, presets, geometry-change safety."""

    def test_defaults_match_the_plan_table(self) -> None:
        """Defaults: conversation preset, 0.50/0.35, lookahead 120, singing off, fail-open, gate."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            def get_param(key: str) -> object:
                """Return the current parameter value from the speech gate node."""
                return node.m_get_parameter(key).m_get_data()

            assert get_param(K.KEY_ON) == K.DEFAULT_ON and get_param(K.KEY_OFF) == K.DEFAULT_OFF
            assert get_param(K.KEY_LOOKAHEAD) == K.DEFAULT_LOOKAHEAD_MS
            assert get_param(K.KEY_ONSET) == 40
            assert get_param(K.KEY_HANGOVER) == 300 and get_param(K.KEY_MIN_HOLD) == 150
            assert get_param(K.KEY_ATTACK) == 5 and get_param(K.KEY_RELEASE) == 40
            assert get_param(K.KEY_FLOOR) == -120
            assert get_param(K.KEY_SINGING) is False and get_param(K.KEY_PTT_ALIGN) is True
            assert get_param(K.KEY_GATE_MODE) == K.MODE_GATE
            assert get_param(K.KEY_FAIL_POLICY) == K.POLICY_OPEN
        except Exception:
            raise
        finally:
            pass

    def test_range_checks_reject_without_mutation(self) -> None:
        """Out-of-domain values are rejected; the param version and values do not change."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            v = node.m_get_param_version()
            for key, bad in (
                (K.KEY_ON, 0.05),
                (K.KEY_OFF, 0.009),
                (K.KEY_LOOKAHEAD, 10),
                (K.KEY_LOOKAHEAD, 4001),
                (K.KEY_LOOKAHEAD, 75.5),
                (K.KEY_SENSITIVITY, 101),
                (K.KEY_RELEASE, 1.0),
                (K.KEY_GATE_MODE, "sideways"),
                (K.KEY_SINGING, "yes"),
            ):
                assert node.m_set_parameter(key, bad).m_is_err(), key
            assert node.m_get_param_version() == v
            for key, ok in ((K.KEY_ON, 0.06), (K.KEY_OFF, 0.01), (K.KEY_LOOKAHEAD, 4000)):
                assert node.m_set_parameter(key, ok).m_is_ok(), key
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_store_is_not_called_out_of_range(self, monkeypatch) -> None:
        """A valid value that cannot be stored answers with its own text."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            monkeypatch.setattr(SpeechGateParameterConfig, "m_commit", lambda *_args: False)
            for result in (
                node.m_set_parameter(K.KEY_ON, 0.6),
                node.m_restore_parameter("backend", "heuristic"),
            ):
                assert result.m_is_err()
                assert result.m_get_message() == SpeechGateConstants.MSG_STORE_FAILED
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_reconfiguration_is_reported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A value the detector could not take over is no success, nor is a rate or a detector."""
        try:
            for step in ("m_configure", "m_configure_rate", "m_install_runner"):
                node = SpeechGateNode(sample_rate=K.RATE)
                assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_HEURISTIC).m_is_ok()
                with monkeypatch.context() as patch:
                    is_host_step = step == "m_install_runner"
                    owner = DetectorRunnerHost if is_host_step else SpeechDecisionEngine
                    patch.setattr(owner, step, lambda *_args: False)
                    if step == "m_configure":
                        assert node.m_set_parameter(K.KEY_ON, 0.6).m_is_err()
                    elif step == "m_configure_rate":
                        assert node.m_set_sample_rate(44100).m_is_err()
                    else:
                        assert node.m_set_parameter(K.KEY_BACKEND, K.BACKEND_SILERO).m_is_err()
                        stored = node.m_get_parameter(K.KEY_BACKEND).m_get_data()
                        assert stored == K.BACKEND_HEURISTIC
                        restored = node.m_restore_parameter(K.KEY_BACKEND, K.BACKEND_SILERO)
                        assert restored.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_batch_is_validate_then_commit(self) -> None:
        """One invalid key rejects the whole batch and leaves every valid key untouched."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            res = node.m_apply_parameter_batch({K.KEY_HANGOVER: 500, K.KEY_ON: 9.0})
            assert res.m_is_err() and res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert node.m_get_parameter(K.KEY_HANGOVER).m_get_data() == 300
        except Exception:
            raise
        finally:
            pass

    def test_sensitivity_macro_mapping(self) -> None:
        """theta_on = 0.80 - 0.60 s/100 and theta_off = max(0.01, theta_on - 0.15)."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            for s, on, off in ((50, 0.50, 0.35), (0, 0.80, 0.65), (100, 0.20, 0.05)):
                assert node.m_set_parameter(K.KEY_SENSITIVITY, s).m_is_ok()
                assert abs(node.m_get_parameter(K.KEY_ON).m_get_data() - on) < 1e-6
                assert abs(node.m_get_parameter(K.KEY_OFF).m_get_data() - off) < 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_the_default_thresholds_are_those_of_the_default_sensitivity(self) -> None:
        """A new default sensitivity or threshold may not leave a fresh gate showing "custom"."""
        try:
            config = SpeechGateParameterConfig()
            params: dict[str, object] = {}
            assert config.m_apply_sensitivity(SpeechGateConstants.DEFAULT_SENSITIVITY, params)
            assert params["onThresh"] == SpeechGateConstants.DEFAULT_ON_THRESH
            assert params["offThresh"] == SpeechGateConstants.DEFAULT_OFF_THRESH
        except Exception:
            raise
        finally:
            pass

    def test_effective_off_threshold_keeps_minimum_gap(self) -> None:
        """Advanced mode: effective off = clamp(off, 0.01, on - 0.05) so on/off never collapse."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            assert node.m_apply_parameter_batch({K.KEY_ON: 0.20, K.KEY_OFF: 0.19}).m_is_ok()
            on = node.m_get_parameter(K.KEY_ON).m_get_data()
            off = node.m_get_parameter(K.KEY_OFF).m_get_data()
            assert off <= on - K.THRESH_GAP_MIN + 1e-9 and off >= K.OFF_FLOOR
        except Exception:
            raise
        finally:
            pass

    def test_presets_load_and_editing_switches_to_custom(self) -> None:
        """Preset values match the plan; touching any key afterwards flips preset to custom."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            expected = {
                "conversation": (0.50, 0.35, 300, 150, 120),
                "noisy_desk": (0.65, 0.45, 350, 200, 120),
                "whisper_sensitive": (0.35, 0.22, 450, 200, 200),
                "fast_ptt": (0.50, 0.35, 150, 100, 60),
            }
            for name, (on, off, hang, hold, look) in expected.items():
                assert node.m_set_parameter(K.KEY_PRESET, name).m_is_ok(), name
                got = [
                    node.m_get_parameter(k).m_get_data()
                    for k in (K.KEY_ON, K.KEY_OFF, K.KEY_HANGOVER, K.KEY_MIN_HOLD, K.KEY_LOOKAHEAD)
                ]
                assert got == [on, off, hang, hold, look], name
            assert node.m_set_parameter(K.KEY_HANGOVER, 321).m_is_ok()
            assert node.m_get_parameter(K.KEY_PRESET).m_get_data() == K.PRESET_CUSTOM
        except Exception:
            raise
        finally:
            pass

    def test_a_preset_survives_a_restart_after_a_moved_sensitivity(self) -> None:
        """The preset takes the sensitivity along, so the saved values select it again."""
        try:
            for name in SpeechGatePresetCatalog.PRESETS:
                node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
                assert node.m_set_parameter(K.KEY_SENSITIVITY, 60.0).m_is_ok()
                assert node.m_set_parameter(K.KEY_PRESET, name).m_is_ok()
                saved = node.m_get_all_parameters()
                on = SpeechGateParameterConfig()
                assert on.m_apply_sensitivity(on.c_ToFloat(saved[K.KEY_SENSITIVITY]), {})
                assert on.m_get(K.KEY_ON) == saved[K.KEY_ON], name
                loaded = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
                mode = loaded.m_get_config_mode()
                assert loaded.m_apply_saved_batch(saved, enabled=True, mode=mode).m_is_ok()
                assert loaded.m_get_all_parameters() == saved
                assert loaded.m_get_parameter(K.KEY_PRESET).m_get_data() == name
        except Exception:
            raise
        finally:
            pass

    def test_whisper_preset_lowers_a_raised_level_condition(self) -> None:
        """KD-018: a raised minLevelDb keeps whispers out, so the whisper preset resets it."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            assert node.m_set_parameter("minLevelDb", -35.0).m_is_ok()
            assert node.m_set_parameter(K.KEY_PRESET, "conversation").m_is_ok()
            assert node.m_get_parameter("minLevelDb").m_get_data() == -35.0
            assert node.m_set_parameter(K.KEY_PRESET, "whisper_sensitive").m_is_ok()
            assert node.m_get_parameter("minLevelDb").m_get_data() == -50.0
            assert node.m_set_parameter("minLevelDb", -40.0).m_is_ok()
            assert node.m_get_parameter(K.KEY_PRESET).m_get_data() == "whisper_sensitive"
        except Exception:
            raise
        finally:
            pass

    def test_lookahead_change_is_click_free_and_resets_state(self) -> None:
        """Changing lookahead mid-stream makes no step above twice the tone's own."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(2000, 0.95), K.HOP_20MS))
            pre = H.s_Run(node, H.s_Tone(1.0))
            assert node.m_set_parameter(K.KEY_LOOKAHEAD, 100).m_is_ok()
            post = H.s_Run(node, H.s_Tone(0.5))
            joined = np.concatenate((pre[-64:], post[:2048]))
            tone_step = float(np.max(np.abs(np.diff(H.s_Tone(0.1)))))
            assert float(np.max(np.abs(np.diff(joined)))) < 2.0 * tone_step
            assert node.m_get_latency_samples() == int(0.100 * K.RATE)
        except Exception:
            raise
        finally:
            pass

    def test_failed_backend_switch_keeps_old_runner(self) -> None:
        """silero_onnx + bad modelPath never replaces the running runner; audio keeps flowing."""
        try:
            node = H.s_Make(
                ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS),
                {K.KEY_BACKEND: K.BACKEND_HEURISTIC},
            )
            H.s_Run(node, H.s_Tone(0.1))
            backend_before = H.s_Metric(node, "vad_backend")
            res = node.m_apply_parameter_batch(
                {K.KEY_BACKEND: K.BACKEND_SILERO, K.KEY_MODEL_PATH: "Z:/nope.onnx"}
            )
            out = H.s_Run(node, H.s_Tone(1.0))
            # Errors (no onnxruntime) or succeeds via fallback; the pinned runner is kept.
            assert res.m_is_err() or H.s_Metric(node, "vad_backend") == backend_before
            assert np.isfinite(out).all() and float(np.max(np.abs(out[-4800:]))) > 0.05
        except Exception:
            raise
        finally:
            pass

    def test_sample_rate_change_supported_rates_and_rejection(self) -> None:
        """44.1 / 48 / 96 kHz are accepted and keep lookahead in ms; invalid rates are rejected."""
        try:
            node = H.s_Make(
                ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS), {K.KEY_LOOKAHEAD: 100}
            )
            for rate in (44100, 96000, 48000):
                assert node.m_set_sample_rate(rate).m_is_ok()
                assert node.m_get_latency_samples() == int(0.100 * rate)
            assert node.m_set_sample_rate(100).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_clear_parameters_restores_defaults(self) -> None:
        """m_clear_parameters returns every changed key to its default."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(5, 0.5), K.HOP_20MS))
            defaults = node.m_get_all_parameters()
            changes: dict[str, object] = {
                K.KEY_ON: 0.7,
                K.KEY_OFF: 0.6,
                K.KEY_ONSET: 10,
                K.KEY_HANGOVER: 700,
                K.KEY_MIN_HOLD: 10,
                K.KEY_ATTACK: 9,
                K.KEY_RELEASE: 90,
                K.KEY_FLOOR: -60,
                K.KEY_LOOKAHEAD: 80,
                K.KEY_SINGING: True,
                K.KEY_PTT_ALIGN: False,
                K.KEY_FAIL_POLICY: K.POLICY_CLOSED,
                "minLevelDb": -20.0,
            }
            assert node.m_apply_parameter_batch(changes).m_is_ok()
            changed = node.m_get_all_parameters()
            assert all(changed[key] != defaults[key] for key in changes)
            assert node.m_clear_parameters()
            assert node.m_get_all_parameters() == defaults
        except Exception:
            raise
        finally:
            pass

    def test_whisper_level_passes_with_the_whisper_preset_only(self) -> None:
        """KD-018: a confident detector still stays shut at -42 dBFS while minLevelDb is -35."""
        try:
            quiet = H.s_Tone(2.0)
            quiet = (quiet * (10.0 ** (-42.0 / 20.0) / float(np.sqrt(np.mean(quiet**2))))).astype(
                np.float32
            )
            peaks = {}
            for name in ("conversation", "whisper_sensitive"):
                node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
                assert node.m_set_parameter("minLevelDb", -35.0).m_is_ok()
                assert node.m_set_parameter(K.KEY_PRESET, name).m_is_ok()
                out = H.s_Run(node, quiet)
                peaks[name] = float(np.max(np.abs(out[-K.RATE // 2 :])))
            assert peaks["conversation"] < 1e-4 < 0.5 * float(np.max(np.abs(quiet)))
            assert peaks["whisper_sensitive"] > 0.9 * float(np.max(np.abs(quiet)))
        except Exception:
            raise
        finally:
            pass
