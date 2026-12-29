"""ResonantCnnRunner honours the VadModelRunner contract with a stub ONNX host (T-13002-07/08)."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate import (
    ResonantCnnConstants,
    ResonantCnnRunner,
    StreamingCmvn,
    VadBackendId,
    VadModelRunner,
    VadRunnerFactory,
)
from tests.support.fake_onnx_session_host import FakeOnnxSessionHost
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestResonantCnnRunner:
    """Contract, state carry-over, I/O validation, factory fallback and the singing toggle."""

    @staticmethod
    def c_Runner(host: FakeOnnxSessionHost) -> ResonantCnnRunner:
        """Loaded runner around the fake host."""
        try:
            runner = ResonantCnnRunner(host)
            assert runner.m_load(__file__).m_is_ok()
            return runner
        except Exception:
            raise
        finally:
            pass

    def test_runner_contract(self) -> None:
        """Identity, geometry, singing support and both probability heads."""
        try:
            runner = self.c_Runner(FakeOnnxSessionHost(0.9, 0.2))
            assert isinstance(runner, VadModelRunner)
            assert runner.m_get_backend_id() == VadBackendId.RESONANT_CNN
            assert runner.m_get_model_sample_rate() == 16000
            assert runner.m_get_hop_samples() == 320 and runner.m_get_hop_ms() == 20.0
            assert runner.m_is_ready() and runner.m_supports_singing()
            out = np.zeros(2, dtype=np.float32)
            assert runner.m_infer_into(np.zeros(320, dtype=np.float32), out) is True
            assert out[0] == pytest.approx(0.9) and out[1] == pytest.approx(0.2)
        except Exception:
            raise
        finally:
            pass

    def test_state_is_carried_and_reset(self) -> None:
        """The recurrent state returned by the model is fed back; reset zeroes it."""
        try:
            host = FakeOnnxSessionHost(state_size=5)
            runner = self.c_Runner(host)
            out = np.zeros(2, dtype=np.float32)
            for _ in range(3):
                runner.m_infer_into(np.zeros(320, dtype=np.float32), out)
            assert [float(f["state_in"][0, 0]) for f in host.m_feeds_seen] == [0.0, 1.0, 2.0]
            assert host.m_feeds_seen[0]["state_in"].shape == (1, 5)
            assert host.m_feeds_seen[0]["features"].shape == (1, 64)
            runner.m_reset()
            runner.m_infer_into(np.zeros(320, dtype=np.float32), out)
            assert float(host.m_feeds_seen[-1]["state_in"][0, 0]) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_window_overlaps_by_192_samples(self) -> None:
        """The window of a hop begins with the last 192 samples of the hop before it."""
        try:
            host = FakeOnnxSessionHost()
            runner = self.c_Runner(host)
            out = np.zeros(2, dtype=np.float32)
            first = np.zeros(320, dtype=np.float32)
            first[-192:] = 0.3 * np.random.default_rng(5).standard_normal(192)
            silence = np.zeros(320, dtype=np.float32)
            runner.m_infer_into(first, out)
            runner.m_infer_into(silence, out)
            mel, cmvn = MelFilterbank(), StreamingCmvn(ResonantCnnConstants.N_MELS)
            bands = np.zeros(ResonantCnnConstants.N_MELS, dtype=np.float32)
            expected = np.zeros(ResonantCnnConstants.N_MELS, dtype=np.float32)
            windows = (
                np.concatenate((np.zeros(192, np.float32), first)),
                np.concatenate((first[-192:], silence)),
            )
            for seen, window in zip(host.m_feeds_seen, windows, strict=True):
                assert mel.m_process_into(window, bands) and cmvn.m_normalize_into(bands, expected)
                np.testing.assert_allclose(seen["features"][0], expected, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_wrong_io_contract_is_rejected(self) -> None:
        """A model with Silero-style inputs is refused and unloaded."""
        try:
            host = FakeOnnxSessionHost(input_names=("input", "state", "sr"))
            res = ResonantCnnRunner(host).m_load(__file__)
            assert res.m_is_err() and not host.m_is_loaded()
        except Exception:
            raise
        finally:
            pass

    def test_output_order_is_resolved_by_name(self) -> None:
        """A model exporting [state_out, probs] still yields the right probabilities."""
        try:
            host = FakeOnnxSessionHost(0.7, 0.3, output_names=("state_out", "probs"))
            runner = self.c_Runner(host)
            out = np.zeros(2, dtype=np.float32)
            assert runner.m_infer_into(np.zeros(320, dtype=np.float32), out) is True
            assert out[0] == pytest.approx(0.7) and out[1] == pytest.approx(0.3)
            bad = FakeOnnxSessionHost(output_names=("probs", "other"))
            assert ResonantCnnRunner(bad).m_load(__file__).m_is_err() and not bad.m_is_loaded()
        except Exception:
            raise
        finally:
            pass

    def test_missing_model_file_falls_back(self, tmp_path: Path) -> None:
        """Missing weights: s_Create errors; the fallback chain still returns a ready runner."""
        try:
            missing = str(tmp_path / "absent.onnx")
            assert VadRunnerFactory.s_Create(VadBackendId.RESONANT_CNN, missing).m_is_err()
            fallback = VadRunnerFactory.s_CreateWithFallback(VadBackendId.RESONANT_CNN, missing)
            assert fallback.m_is_ready()
            assert fallback.m_get_backend_id() != VadBackendId.RESONANT_CNN
        except Exception:
            raise
        finally:
            pass

    def test_singing_toggle_with_cnn_backend(self) -> None:
        """p_eff = max(speech, singing) only when singingOpensGate is on (runner as injected)."""
        try:
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            closed = H.s_Make(self.c_Runner(FakeOnnxSessionHost(0.05, 0.95)), params)
            out = H.s_Run(closed, H.s_Tone(2.0))
            assert float(np.max(np.abs(out[-K.RATE :]))) < 1e-3
            opened = H.s_Make(
                self.c_Runner(FakeOnnxSessionHost(0.05, 0.95)), {**params, K.KEY_SINGING: True}
            )
            out = H.s_Run(opened, H.s_Tone(2.0))
            assert float(np.sqrt(np.mean(out[-K.RATE :] ** 2))) > 0.15
        except Exception:
            raise
        finally:
            pass
