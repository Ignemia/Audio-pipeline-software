"""Smoke tests verifying each implemented DSP node processes real vocal audio."""

from typing import Any

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode, CompressorTelemetryKeys
from src.dsp_nodes.eq import EqNode, EqParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.io_common import IoNodeTelemetryKeys
from src.dsp_nodes.limiter import LimiterTelemetryKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Rms_Db, Smoke_Run_Blocks
from tests.support import SampleAudio

pytestmark = pytest.mark.smoke


class TestSmokeNodes:
    """Each implemented node processes real audio."""

    def test_mic_input_removes_dc(self) -> None:
        """Verify MicInputNode DC blocker attenuates DC offset on real audio."""
        try:
            clip = SampleAudio.s_WithDc(SmokeSignals.s_Vocal())
            out = Smoke_Run_Blocks(MicInputNode(sample_rate=SmokeConstants.RATE), clip)
            assert np.isfinite(out).all()
            assert abs(float(np.mean(out[SmokeConstants.RATE :]))) < abs(float(np.mean(clip)))
        except Exception:
            raise
        finally:
            pass

    def test_virtual_output_bounded_with_boost(self) -> None:
        """Verify VirtualOutputNode enforces digital ceiling when boosted."""
        try:
            node = VirtualOutputNode(sample_rate=SmokeConstants.RATE)
            node.m_set_parameter("gain", 12.0)
            out = Smoke_Run_Blocks(node, SmokeSignals.s_Vocal())
            assert (
                np.isfinite(out).all()
                and float(np.max(np.abs(out))) <= SmokeConstants.PEAK_LIMIT
            )
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert metrics[IoNodeTelemetryKeys.CLIPPED_SAMPLES] > 0
        except Exception:
            raise
        finally:
            pass

    def test_gate_attenuates_and_reports(self) -> None:
        """Verify NoiseGateNode attenuates below threshold and reports gain_linear."""
        try:
            node = NoiseGateNode(sample_rate=SmokeConstants.RATE)
            node.m_set_parameter(GateParamKeys.THRESH, SmokeConstants.GATE_THRESH)
            node.m_set_parameter(GateParamKeys.CLOSE_THRESH, SmokeConstants.GATE_CLOSE)
            clip = SmokeSignals.s_Vocal()
            out = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(out).all() and Smoke_Rms_Db(out) <= Smoke_Rms_Db(clip) + 0.01
            size = SmokeConstants.PAUSE_WINDOW
            windows = [slice(at, at + size) for at in range(0, clip.shape[0] - size + 1, size)]
            levels = [Smoke_Rms_Db(clip[window]) for window in windows]
            first_voice = next(
                index for index, db in enumerate(levels) if db > SmokeConstants.GATE_THRESH
            )
            drops = [
                level - Smoke_Rms_Db(out[window])
                for level, window in zip(levels[first_voice:], windows[first_voice:], strict=True)
                if level < SmokeConstants.GATE_CLOSE
            ]
            # Hold and release keep the start of a pause loud; later in it the gate has closed.
            assert max(drops) >= SmokeConstants.GATE_MIN_PAUSE_DROP_DB, drops
            assert "gain_linear" in node.m_get_telemetry().m_to_dict()["custom_metrics"]
        except Exception:
            raise
        finally:
            pass

    def test_aec_with_reference_reduces_echo(self) -> None:
        """Verify EchoCancellationNode attenuates echo when supplied reference audio."""
        try:
            ref = SampleAudio.s_Seconds(6.0, 1.0)
            mic = SampleAudio.s_EchoOf(ref)
            with_ref = Smoke_Run_Blocks(
                EchoCancellationNode(sample_rate=SmokeConstants.RATE), mic, ref
            )
            without = Smoke_Run_Blocks(EchoCancellationNode(sample_rate=SmokeConstants.RATE), mic)
            tail = slice(-SmokeConstants.RATE, None)
            assert np.isfinite(with_ref).all()
            assert Smoke_Rms_Db(with_ref[tail]) < Smoke_Rms_Db(without[tail]) - 3.0
        except Exception:
            raise
        finally:
            pass

    def test_equalizer_shapes_vocal(self) -> None:
        """Verify EqNode raises the lows and lowers the highs of a voice as its curve says."""
        try:
            clip = SmokeSignals.s_Vocal()
            node = EqNode(sample_rate=SmokeConstants.RATE)
            assert node.m_set_parameter(EqParamKeys.GAINS, SmokeConstants.EQ_GAINS).m_is_ok()
            out = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(out).all()
            hertz = np.fft.rfftfreq(clip.shape[0], 1.0 / SmokeConstants.RATE)
            power_in, power_out = (np.abs(np.fft.rfft(audio)) ** 2 for audio in (clip, out))
            for low_hz, high_hz, gain_db in SmokeConstants.EQ_REGIONS:
                region = (hertz >= low_hz) & (hertz <= high_hz)
                change = float(np.sum(power_out[region]) / np.sum(power_in[region]))
                assert abs(10.0 * np.log10(change) - gain_db) <= SmokeConstants.EQ_TOL_DB
        except Exception:
            raise
        finally:
            pass

    def test_passthrough_is_identity_by_default(self) -> None:
        """Verify PassthroughAudioNode returns exact input when transparent."""
        try:
            clip = SmokeSignals.s_Vocal()
            out = Smoke_Run_Blocks(
                PassthroughAudioNode("stub", "Stub", sample_rate=SmokeConstants.RATE), clip
            )
            np.testing.assert_array_equal(out, clip)
        except Exception:
            raise
        finally:
            pass

    def test_compressor_levels_vocal_and_reports_lufs(self) -> None:
        """Verify CompressorNode stays finite and emits LUFS/gain-reduction telemetry."""
        try:
            boost = DspUnitConverter.s_DbToLinear(SmokeConstants.COMP_BOOST_DB)
            clip = (SmokeSignals.s_Vocal() * boost).astype(np.float32)
            node = CompressorNode(sample_rate=SmokeConstants.RATE)
            out = np.zeros_like(clip)
            reductions: list[float] = []
            metrics: dict[str, Any] = {}
            for at in range(0, clip.shape[0], SmokeConstants.BLOCK):
                block = slice(at, at + SmokeConstants.BLOCK)
                out[block] = node.m_process(clip[block].copy())
                metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
                reductions.append(float(metrics[CompressorTelemetryKeys.GAIN_REDUCTION_DB]))
            assert np.isfinite(out).all()
            assert CompressorTelemetryKeys.MOMENTARY_LUFS in metrics
            # Published as a negative number of dB.
            assert min(reductions) <= -SmokeConstants.COMP_MIN_REDUCTION_DB
            assert max(reductions) <= 0.0
        except Exception:
            raise
        finally:
            pass

    def test_limiter_clamps_boosted_vocal_true_peak(self) -> None:
        """Verify PeakLimiterNode bounds boosted vocal output below -1 dBTP."""
        try:
            clip = (SmokeSignals.s_Vocal().copy() * DspUnitConverter.s_DbToLinear(18.0)).astype(
                np.float32
            )
            ceiling = DspUnitConverter.s_DbToLinear(SmokeConstants.LIMITER_CEILING_DB)
            assert float(np.max(np.abs(clip))) > ceiling
            node = PeakLimiterNode(sample_rate=SmokeConstants.RATE)
            out = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(out).all()
            assert float(np.max(np.abs(out))) <= ceiling + SmokeConstants.LIMITER_PEAK_TOL
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert float(metrics[LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP]) <= -1.0 + 0.05
        except Exception:
            raise
        finally:
            pass
