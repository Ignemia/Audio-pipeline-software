"""The dry microphone and the clean voice are mixed sample-aligned (no comb filter)."""

import numpy as np
import pytest

from src.dsp_nodes.denoise import DenoiseParamKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

SETTLE = 24000


class TestDenoiseDryAlignment:
    """An engine that changes nothing must leave only a delay."""

    @pytest.mark.parametrize("limit", [6.0, 28.0, 60.0])
    @pytest.mark.parametrize("block", [64, 256, 480, 512, 1000, 2048, 8192])
    def test_dry_and_wet_are_sample_aligned(self, block: int, limit: float) -> None:
        """Wet + g * dry on delayed input: any misalignment shows as an error above -80 dB."""
        try:
            engine = FakeDenoiseEngine(core_latency=1440)
            node = DenoiseHarness.s_Make(
                FakeDenoiseEngineFactory(engine), {DenoiseParamKeys.LIMIT: limit}
            )
            noise = np.random.default_rng(5).standard_normal(96000).astype(np.float32) * 0.1
            out = DenoiseHarness.s_Run(node, noise, block)
            end = noise.size // block * block
            delay = node.m_get_latency_samples()
            assert delay == 1440 + DenoiseHarness.HOP + max(block, DenoiseHarness.HOP)
            assert (
                DenoiseHarness.s_ErrorDb(out[SETTLE:end], noise[SETTLE - delay : end - delay])
                < -80.0
            )
        except Exception:
            raise
        finally:
            pass

    def test_limit_sets_how_much_noise_stays(self) -> None:
        """With a silent engine only g * dry is left: 10^(-limit/20), and nothing at 60 dB."""
        try:
            noise = np.random.default_rng(6).standard_normal(96000).astype(np.float32) * 0.1
            for limit, gain in ((6.0, 10 ** (-6 / 20)), (28.0, 10 ** (-28 / 20)), (60.0, 0.0)):
                node = DenoiseHarness.s_Make(
                    FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=0.0)),
                    {DenoiseParamKeys.LIMIT: limit},
                )
                out = DenoiseHarness.s_Run(node, noise, 512)
                delay = node.m_get_latency_samples()
                end = noise.size // 512 * 512
                expected = noise[SETTLE - delay : end - delay] * gain
                assert np.max(np.abs(out[SETTLE:end] - expected)) < 1e-4
        except Exception:
            raise
        finally:
            pass

    def test_stability_buffer_adds_its_own_delay(self) -> None:
        """20 ms of extra buffer delays the voice by exactly 960 samples."""
        try:
            delays = []
            for stability in (0.0, 20.0):
                node = DenoiseHarness.s_Make(
                    FakeDenoiseEngineFactory(FakeDenoiseEngine()),
                    {DenoiseParamKeys.STABILITY_MS: stability},
                )
                noise = np.random.default_rng(7).standard_normal(48000).astype(np.float32) * 0.1
                out = DenoiseHarness.s_Run(node, noise, 480)
                delay = node.m_get_latency_samples()
                assert (
                    DenoiseHarness.s_ErrorDb(out[SETTLE:], noise[SETTLE - delay : -delay]) < -80.0
                )
                delays.append(delay)
            assert delays[1] - delays[0] == 960
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [44100, 96000])
    def test_other_rates_stay_aligned(self, rate: int) -> None:
        """Away from 48 kHz the resamplers' delay is part of the reported delay."""
        try:
            node = DenoiseHarness.s_Make(
                FakeDenoiseEngineFactory(FakeDenoiseEngine()), {DenoiseParamKeys.LIMIT: 6.0}, rate
            )
            tones = sum(DenoiseHarness.s_Tone(2.0, hz, 0.1, rate) for hz in (130.0, 410.0, 970.0))
            signal = np.asarray(tones, np.float32)
            out = DenoiseHarness.s_Run(node, signal, 512)
            end = signal.size // 512 * 512
            delay = node.m_get_latency_samples()
            assert (
                DenoiseHarness.s_ErrorDb(out[rate:end], signal[rate - delay : end - delay]) < -30.0
            )
        except Exception:
            raise
        finally:
            pass

    def test_no_model_means_no_delay(self) -> None:
        """Without an installed model the microphone passes through unchanged and undelayed."""
        try:
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(None))
            noise = np.random.default_rng(8).standard_normal(4800).astype(np.float32) * 0.1
            assert np.array_equal(DenoiseHarness.s_Run(node, noise, 480), noise)
            assert node.m_get_latency_samples() == 0
        except Exception:
            raise
        finally:
            pass
