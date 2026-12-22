"""DpdfNetEngine: same output as the published loop, true delay, and no NaN ever leaves it."""

from typing import Any

import numpy as np
import pytest

from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    ModelAssetCatalog,
    ModelAssetLocator,
    OnnxSessionHost,
)
from tests.support import SampleAudio
from tests.support.denoise_harness import DenoiseHarness as H
from tests.support.dpdf_net_reference_loop import DpdfNetReferenceLoop
from tests.support.fake_dpdf_net_session_host import FakeDpdfNetSessionHost


class TestDpdfNetEngine:
    """The processor device is used here: same graph, no graphics card needed."""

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
            for start in range(0, signal.size - H.HOP + 1, H.HOP):
                assert engine.m_process_hop(
                    signal[start : start + H.HOP], out[start : start + H.HOP]
                )
            return out
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "model_id", [InferenceConstants.ID_DPDFNET2, InferenceConstants.ID_DPDFNET8]
    )
    def test_matches_reference_output(self, model_id: str) -> None:
        """At least 60 dB match, and the reported delay is where the output really lines up."""
        try:
            engine_class = H.s_Class("DpdfNetEngine")
            path = self.c_ModelPath(model_id)
            signal = SampleAudio.s_Seconds(2.0, 2.0)
            signal = signal[: signal.size // H.HOP * H.HOP]
            engine = engine_class(path, InferenceDevice.CPU)
            assert engine.m_start().m_is_ok()
            out = self.c_Hops(engine, signal)
            reference = DpdfNetReferenceLoop.s_Run(path, signal)
            assert H.s_ErrorDb(out, reference) < -60.0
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
            engine = H.s_Class("DpdfNetEngine")("x.onnx", InferenceDevice.CPU, session_host=host)
            assert engine.m_start().m_is_ok()
            hop_in = H.s_Tone(0.01)
            hop_out = np.zeros(H.HOP, np.float32)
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
            engine = H.s_Class("DpdfNetEngine")("x.onnx", InferenceDevice.CPU, session_host=host)
            assert engine.m_start().m_is_ok()
            hop_out = np.zeros(H.HOP, np.float32)
            assert not engine.m_process_hop(np.full(H.HOP, np.nan, np.float32), hop_out)
            for _ in range(3):
                assert engine.m_process_hop(H.s_Tone(0.01), hop_out)
                assert np.all(np.isfinite(hop_out))
            assert all(np.all(np.isfinite(state)) for state in host.m_states_seen)
        except Exception:
            raise
        finally:
            pass

    def test_load_failure_is_returned(self) -> None:
        """A model that does not load is an error, not an exception."""
        try:
            host = FakeDpdfNetSessionHost()
            host.m_can_load = False
            engine = H.s_Class("DpdfNetEngine")("x.onnx", InferenceDevice.CPU, session_host=host)
            started = engine.m_start()
            assert started.m_is_err() and "scripted load failure" in started.m_get_message()
        except Exception:
            raise
        finally:
            pass
