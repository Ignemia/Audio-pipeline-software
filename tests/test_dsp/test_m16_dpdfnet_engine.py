"""DpdfNetEngine: same output as the published loop, true delay, and no NaN ever leaves it."""

from typing import Any

import numpy as np
import pytest

from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    OnnxSessionHost,
)
from src.dsp_nodes.denoise import DpdfNetEngine
from tests.support import SampleAudio
from tests.support.denoise_harness import DenoiseHarness
from tests.support.dpdf_net_reference_loop import DpdfNetReferenceLoop
from tests.support.fake_dpdf_net_session_host import FakeDpdfNetSessionHost


class TestDpdfNetEngine:
    """DPDFNet runs on the processor only."""

    @staticmethod
    def c_ModelPath(model_id: str) -> str:
        """Return the verified model file, or skip."""
        try:
            spec = ModelAssetCatalog.s_Get(model_id).m_get_data()
            assert spec is not None
            found = ModelAssetLocator().m_resolve(spec)
            if found.m_is_err() or not OnnxSessionHost.s_IsRuntimeAvailable():
                pytest.skip(f"{model_id} or onnxruntime is not installed")
            return str(found.m_get_data())
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Hops(engine: Any, signal: np.ndarray) -> np.ndarray:
        """Feed whole hops; every hop must succeed."""
        try:
            out = np.zeros_like(signal)
            for start in range(0, signal.size - DenoiseHarness.HOP + 1, DenoiseHarness.HOP):
                assert engine.m_process_hop(
                    signal[start : start + DenoiseHarness.HOP],
                    out[start : start + DenoiseHarness.HOP],
                )
            return out
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "model_id", [ModelAssetId.DPDFNET_2.value, ModelAssetId.DPDFNET_8.value]
    )
    def test_matches_reference_output(self, model_id: str) -> None:
        """At least 60 dB match, and the reported delay is where the output really lines up."""
        try:
            path = self.c_ModelPath(model_id)
            signal = SampleAudio.s_Seconds(2.0, 2.0)
            signal = signal[: signal.size // DenoiseHarness.HOP * DenoiseHarness.HOP]
            engine = DpdfNetEngine(path)
            assert engine.m_start().m_is_ok()
            out = self.c_Hops(engine, signal)
            reference = DpdfNetReferenceLoop.s_Run(path, signal)
            assert DenoiseHarness.s_ErrorDb(out, reference) < -60.0
            lags = np.correlate(out[4800:].astype(np.float64), signal[4800:-7200], "valid")
            assert abs(int(np.argmax(lags)) - engine.m_get_core_latency_samples()) <= 1
            assert engine.m_reset()
            assert np.array_equal(self.c_Hops(engine, signal), out)
            assert engine.m_close() and not engine.m_is_alive()
        except Exception:
            raise
        finally:
            pass

    def test_nan_resets_and_faults(self) -> None:
        """A NaN frame returns False with a finite hop, clears the state, then recovers."""
        try:
            host = FakeDpdfNetSessionHost()
            engine = DpdfNetEngine("x.onnx", session_host=host)
            assert engine.m_start().m_is_ok()
            hop_in = DenoiseHarness.s_Tone(0.01)
            hop_out = np.zeros(DenoiseHarness.HOP, np.float32)
            for _ in range(5):
                assert engine.m_process_hop(hop_in, hop_out)
            host.m_bad_calls = 1
            assert not engine.m_process_hop(hop_in, hop_out)
            assert np.all(np.isfinite(hop_out))
            assert engine.m_process_hop(hop_in, hop_out)
            assert np.all(np.isfinite(hop_out))
            fresh = np.zeros(host.STATE_SIZE, np.float32)
            fresh[:4] = host.INIT_VALUE
            assert np.array_equal(host.m_states_seen[-1], fresh)
        except Exception:
            raise
        finally:
            pass

    def test_nan_input_never_reaches_the_model_state(self) -> None:
        """A broken microphone block is refused before inference and leaves no trace."""
        try:
            host = FakeDpdfNetSessionHost()
            engine = DpdfNetEngine("x.onnx", session_host=host)
            assert engine.m_start().m_is_ok()
            hop_out = np.zeros(DenoiseHarness.HOP, np.float32)
            assert not engine.m_process_hop(
                np.full(DenoiseHarness.HOP, np.nan, np.float32), hop_out
            )
            for _ in range(3):
                assert engine.m_process_hop(DenoiseHarness.s_Tone(0.01), hop_out)
                assert np.all(np.isfinite(hop_out))
            assert all(np.all(np.isfinite(state)) for state in host.m_states_seen)
        except Exception:
            raise
        finally:
            pass

    def test_bad_start_state_reports_its_own_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A damaged value is not reported as "not the expected model"."""
        try:
            host = FakeDpdfNetSessionHost()
            meta = {**host.m_script_metadata(), "erb_norm_init": "0.25,broken"}
            monkeypatch.setattr(host, "m_get_metadata", lambda: meta)
            started = DpdfNetEngine("x.onnx", session_host=host).m_start()
            assert started.m_is_err() and "broken" in started.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_load_failure_is_returned(self) -> None:
        """A model that does not load is an error, not an exception."""
        try:
            host = FakeDpdfNetSessionHost()
            host.m_can_load = False
            engine = DpdfNetEngine("x.onnx", session_host=host)
            started = engine.m_start()
            assert started.m_is_err() and "scripted load failure" in started.m_get_message()
        except Exception:
            raise
        finally:
            pass
