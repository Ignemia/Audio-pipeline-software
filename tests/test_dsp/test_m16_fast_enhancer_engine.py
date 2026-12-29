"""FastEnhancerEngine: fixed true delay, bad frames, and the comparison with the processor."""

from typing import Any

import numpy as np
import pytest

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineId,
    DenoiseOutputCheck,
    FastEnhancerEngine,
)
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_fast_enhancer_session_host import FakeFastEnhancerSessionHost

CARD = InferenceDeviceInfo(InferenceDevice.DIRECTML, "gpu-x-0", "Card", GpuVendor.AMD, 8000)
SMALL = DenoiseConstants.MODELS[DenoiseEngineId.FASTENHANCER_S]
MEDIUM = DenoiseConstants.MODELS[DenoiseEngineId.FASTENHANCER_M]


class TestFastEnhancerEngine:
    """The session returns every spectrum unchanged, so the output is the delayed input."""

    @staticmethod
    def c_Start(hop: int) -> tuple[Any, FakeFastEnhancerSessionHost]:
        """Return a started engine and its session."""
        try:
            host = FakeFastEnhancerSessionHost()
            facts = SMALL if hop == SMALL.m_hop_samples else MEDIUM
            engine = FastEnhancerEngine("x.onnx", facts, CARD, host)
            assert engine.m_start().m_is_ok()
            return engine, host
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(engine: Any, signal: np.ndarray) -> np.ndarray:
        """Feed whole blocks; every block must succeed."""
        try:
            out = np.zeros_like(signal)
            for start in range(0, signal.size, DenoiseHarness.HOP):
                assert engine.m_process_hop(
                    signal[start : start + DenoiseHarness.HOP],
                    out[start : start + DenoiseHarness.HOP],
                )
            return out
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("hop", "delay"), [(512, 992), (320, 864)])
    def test_output_is_the_input_later(self, hop: int, delay: int) -> None:
        """The reported delay is exact for both sizes, also after a reset."""
        try:
            engine, host = self.c_Start(hop)
            assert host.m_device_seen is CARD
            assert engine.m_get_core_latency_samples() == delay
            noise = (
                np.random.default_rng(3)
                .standard_normal(100 * DenoiseHarness.HOP)
                .astype(np.float32)
                * 0.1
            )
            for _ in range(2):
                out = self.c_Run(engine, noise)
                assert DenoiseHarness.s_ErrorDb(out[4800:], noise[4800 - delay : -delay]) < -80.0
                assert engine.m_reset()
        except Exception:
            raise
        finally:
            pass

    def test_bad_frames_are_silent_and_leave_no_trace(self) -> None:
        """NaN from the model or the microphone gives silence; then the stream starts anew."""
        try:
            engine, host = self.c_Start(512)
            tone, out = DenoiseHarness.s_Tone(0.01), np.ones(DenoiseHarness.HOP, np.float32)
            assert not engine.m_process_hop(np.full(DenoiseHarness.HOP, np.nan, np.float32), out)
            assert not out.any()
            host.m_bad_calls = 1
            results = [engine.m_process_hop(tone, out) for _ in range(8)]
            assert results.count(False) == 1 and np.isfinite(out).all() and engine.m_is_alive()
            assert engine.m_close() and not engine.m_process_hop(tone, out)
        except Exception:
            raise
        finally:
            pass

    def test_a_restart_looks_the_card_up_again(self) -> None:
        """The card's number may have moved; a card that is gone is not replaced by another."""
        try:
            host = FakeFastEnhancerSessionHost()
            moved = InferenceDeviceInfo(InferenceDevice.DIRECTML, CARD.m_key, "Card", index=3)
            found: list[InferenceDeviceInfo | None] = [moved, None]
            engine = FastEnhancerEngine("x.onnx", SMALL, CARD, host, lambda _: found.pop(0))
            assert engine.m_start().m_is_ok() and host.m_device_seen is CARD  # no second look
            assert engine.m_close() and engine.m_start().m_is_ok()
            assert host.m_device_seen is moved
            assert engine.m_close()
            gone = engine.m_start()
            assert gone.m_is_err() and gone.m_get_message() == DenoiseConstants.MSG_DEVICE_GONE
            assert not engine.m_is_alive()
        except Exception:
            raise
        finally:
            pass

    def test_wrong_model_file_is_refused(self) -> None:
        """A file with other tensors is an error, not a crash."""
        try:
            host = FakeFastEnhancerSessionHost()
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(host, "SHAPES", (("spec_in", (1, 257, 1, 2)), ("cache", (1, 4))))
                started = FastEnhancerEngine("x.onnx", SMALL, CARD, host).m_start()
            assert started.m_is_err() and started.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_npu_output_must_match_the_processor(self) -> None:
        """The same sound passes; silence or half the level does not."""
        try:
            check = DenoiseOutputCheck()
            for gain, expected in ((1.0, True), (0.5, False), (0.0, False)):
                engine, reference = FakeDenoiseEngine(gain=gain), FakeDenoiseEngine()
                assert engine.m_start().m_is_ok() and reference.m_start().m_is_ok()
                assert check.m_matches(engine, reference).m_is_ok() == expected
        except Exception:
            raise
        finally:
            pass
