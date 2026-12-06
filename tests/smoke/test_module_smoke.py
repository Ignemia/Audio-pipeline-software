"""Per-module smoke tests on the real vocal sample: every library runs on real audio and stays
finite
and bounded.
"""

import math
from typing import Any

import numpy as np
import pytest

from main import DefaultPipelineCatalog
from src.audio.loopback_target_resolver import LoopbackTargetResolver
from src.config.environment import RuntimeEnvironmentMode
from src.dsp_core import NodeIds, NodeRegistry
from src.dsp_graph import AudioPipelineService, AuditionMode, AuditionSelection
from src.dsp_math import (
    AudioHopFramer,
    BiquadDesigner,
    BiquadSosCascade,
    CascadedBoxSmoother,
    CircularDelayLine,
    DcBlockerFilter,
    DspUnitConverter,
    FftEngine,
    FilterKind,
    KWeightingLoudnessMeter,
    LevelMeter,
    OnePoleSmoother,
    ParameterSmoother,
    ScratchBuffer,
    SlidingWindowMin,
    StftFrameProcessor,
    StreamingResampler,
    SubWindowMinimum,
    TruePeakOversampler,
    WindowFactory,
)
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode, CompressorTelemetryKeys
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.limiter import LimiterTelemetryKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_output_controls import (
    CeilingCap,
    GainStage,
    GainStageConfig,
    HeadroomMeter,
    SafetyLimiter,
)
from tests.support.sample_audio import SampleAudio, SampleAudioConstants

pytestmark = pytest.mark.smoke


class SmokeConstants:
    """Smoke geometry and loose acceptance bounds."""

    SECONDS: float = 3.0
    OFFSET_S: float = 2.0
    BLOCK: int = SampleAudioConstants.BLOCK
    RATE: int = SampleAudioConstants.RATE
    LOW_RATE: int = 16000
    STFT_HOP: int = 128
    STFT_SKIP_BLOCKS: int = 8
    STFT_TOL: float = 5e-3
    RESAMPLE_RATIO_TOL: int = 8
    ROUNDTRIP_RMS_TOL_DB: float = 1.5
    GAIN_DB: float = 6.0
    CAP_DB: float = -6.0
    SMOOTH_MS: float = 5.0
    MAX_SMOOTH_MS: float = 30.0
    PEAK_LIMIT: float = 1.0
    GATE_THRESH: float = -35.0
    GATE_CLOSE: float = -45.0
    MESSAGE: str = "x"
    V4_CHAIN: tuple = (
        NodeIds.INPUT,
        NodeIds.AEC,
        NodeIds.GATE,
        NodeIds.COMP,
        NodeIds.LIMITER,
        NodeIds.OUTPUT,
    )


class SmokeSignals:
    """Cached real-audio excerpts."""

    @classmethod
    def vocal(cls) -> np.ndarray:
        return SampleAudio.seconds(SmokeConstants.SECONDS, SmokeConstants.OFFSET_S)


def _run_blocks(node: Any, signal: np.ndarray, ref: np.ndarray | None = None) -> np.ndarray:
    out = np.zeros_like(signal)
    for idx in range(0, signal.shape[0], SmokeConstants.BLOCK):
        if ref is not None:
            node.m_set_reference_buffer(ref[idx : idx + SmokeConstants.BLOCK].copy(), True)
        out[idx : idx + SmokeConstants.BLOCK] = node.m_process(
            signal[idx : idx + SmokeConstants.BLOCK].copy()
        )
    return out


def _rms_db(x: np.ndarray) -> float:
    return LevelMeter.s_RmsDbfs(x, np.float64)


class TestSmokeSample:
    """The committed sample is usable."""

    def test_sample_is_48k_mono_speech(self) -> None:
        full = SampleAudio.full()
        assert full.shape[0] > SmokeConstants.RATE * 10
        assert np.isfinite(full).all() and float(np.max(np.abs(full))) <= SmokeConstants.PEAK_LIMIT
        assert _rms_db(full) > -50.0


class TestSmokeDspMath:
    """dsp_math primitives on real audio."""

    def test_unit_level_and_smoothing(self) -> None:
        clip = SmokeSignals.vocal()
        assert (
            math.isfinite(LevelMeter.s_RmsDbfs(clip))
            and LevelMeter.s_Peak(clip) <= SmokeConstants.PEAK_LIMIT
        )
        assert (
            abs(DspUnitConverter.s_LinearToDb(DspUnitConverter.s_DbToLinear(-12.0)) - (-12.0))
            < 1e-9
        )
        assert 0.0 < OnePoleSmoother.s_Blend(0.0, 1.0, 0.9) < 1.0
        smoother = ParameterSmoother(1.0, SmokeConstants.RATE, SmokeConstants.SMOOTH_MS)
        smoother.m_set_target(0.5)
        ramp = np.ones(SmokeConstants.BLOCK, dtype=np.float32)
        assert smoother.m_fill_ramp(ramp, SmokeConstants.BLOCK) is True and np.isfinite(ramp).all()

    def test_filters_dc_and_delay(self) -> None:
        clip = SmokeSignals.vocal()
        dc_in = SampleAudio.with_dc(clip)
        out = np.zeros_like(dc_in)
        DcBlockerFilter(sample_rate=SmokeConstants.RATE).m_process_into(dc_in, out)
        assert abs(float(np.mean(out[SmokeConstants.RATE :]))) < abs(float(np.mean(dc_in)))
        cascade = BiquadSosCascade()
        wn = 4000.0 / (SmokeConstants.RATE / 2.0)
        cascade.m_set_sos(BiquadDesigner.s_ButterSos(FilterKind.LOWPASS, 4, wn))
        low = np.zeros_like(clip)
        cascade.m_process_into(clip, low)
        assert np.isfinite(low).all() and _rms_db(low) <= _rms_db(clip) + 0.1
        delay = CircularDelayLine(max_delay_samples=2048)
        dst = np.zeros(SmokeConstants.BLOCK, dtype=np.float32)
        for idx in range(0, SmokeConstants.BLOCK * 20, SmokeConstants.BLOCK):
            delay.m_write_and_read(clip[idx : idx + SmokeConstants.BLOCK], dst, 300)
        assert np.isfinite(dst).all()

    def test_stft_roundtrip_fft_window_resampler_framer(self) -> None:
        clip = SmokeSignals.vocal()
        stft = StftFrameProcessor()
        hop = stft.m_get_hop_size()
        recon = np.zeros(hop, dtype=np.float32)
        energy_in = energy_out = 0.0
        for idx in range(0, hop * 200, hop):
            spec = stft.m_analyze_block(clip[idx : idx + hop])
            stft.m_synthesize_block(spec, recon)
            if idx >= hop * SmokeConstants.STFT_SKIP_BLOCKS:
                energy_in += float(np.sum(np.square(clip[idx : idx + hop])))
                energy_out += float(np.sum(np.square(recon)))
        assert energy_in > 0 and abs(energy_out / energy_in - 1.0) < 0.5
        x = clip[:512]
        np.testing.assert_allclose(
            FftEngine.s_Irfft(FftEngine.s_Rfft(x, n=512), n=512), x, atol=1e-5
        )
        assert abs(float(WindowFactory.s_HannPeriodic(512)[0])) < 1e-12
        down = StreamingResampler(SmokeConstants.RATE, SmokeConstants.LOW_RATE)
        low = np.concatenate(
            [down.m_process(clip[i : i + 480]) for i in range(0, clip.shape[0] - 480, 480)]
        )
        expected = clip.shape[0] // 3
        assert (
            abs(low.shape[0] - expected) < SmokeConstants.RESAMPLE_RATIO_TOL * 100
            and np.isfinite(low).all()
        )
        up = StreamingResampler(SmokeConstants.LOW_RATE, SmokeConstants.RATE)
        back = np.concatenate(
            [up.m_process(low[i : i + 160]) for i in range(0, low.shape[0] - 160, 160)]
        )
        assert (
            abs(
                _rms_db(back[SmokeConstants.RATE :])
                - _rms_db(clip[SmokeConstants.RATE : back.shape[0]])
            )
            < 6.0
        )
        framer = AudioHopFramer(hop_size=SmokeConstants.STFT_HOP)
        framer.m_push_pair(clip[:512], clip[:512], 512)
        a = np.zeros(SmokeConstants.STFT_HOP, dtype=np.float32)
        b = np.zeros(SmokeConstants.STFT_HOP, dtype=np.float32)
        assert framer.m_has_hop() and framer.m_pop_hop_pair(a, b)

    def test_min_stats_and_scratch(self) -> None:
        clip = SmokeSignals.vocal()
        tracker = SubWindowMinimum(257)
        spec = np.abs(FftEngine.s_Rfft(clip[:512], n=512)).astype(np.float32) ** 2
        tracker.m_prime(spec[:257])
        for idx in range(64):
            frame = clip[idx * 128 : idx * 128 + 512]
            tracker.m_update(
                (np.abs(FftEngine.s_Rfft(frame, n=512)) ** 2).astype(np.float32)[:257], 8
            )
        assert np.all(np.isfinite(tracker.m_get_minimum())) and np.all(tracker.m_get_minimum() >= 0)
        arr = np.zeros(8, dtype=np.float32)
        assert ScratchBuffer.s_Ensure(arr, 16).shape[0] == 16

    def test_dynamics_primitives_on_vocal(self) -> None:
        clip = SmokeSignals.vocal()
        tp = TruePeakOversampler()
        tp_peaks = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
        sw = SlidingWindowMin(window_len=73)
        min_out = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
        box = CascadedBoxSmoother(span_samples=72)
        box_out = np.zeros(SmokeConstants.BLOCK, dtype=np.float64)
        lufs = KWeightingLoudnessMeter(sample_rate=SmokeConstants.RATE)
        for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
            cnt = min(SmokeConstants.BLOCK, clip.shape[0] - idx)
            blk = clip[idx : idx + cnt]
            assert math.isfinite(tp.m_detect_peaks_into(blk, tp_peaks[:cnt], cnt))
            assert sw.m_process_block_into(tp_peaks[:cnt], min_out[:cnt], cnt) == cnt
            assert box.m_process_block_into(min_out[:cnt], box_out[:cnt], cnt) == cnt
            assert math.isfinite(lufs.m_process_block(blk, cnt))
        assert np.isfinite(box_out).all()
        assert -120.0 <= lufs.m_get_momentary_lufs() <= 24.0


class TestSmokeOutputControls:
    """Level stages on real audio."""

    def test_gain_cap_headroom_chain(self) -> None:
        clip = SmokeSignals.vocal().copy()
        gain = GainStage(
            SmokeConstants.RATE,
            GainStageConfig(
                -24.0,
                24.0,
                SmokeConstants.SMOOTH_MS,
                SmokeConstants.MAX_SMOOTH_MS,
                SmokeConstants.MESSAGE,
                SmokeConstants.MESSAGE,
            ),
        )
        cap = CeilingCap(SmokeConstants.RATE, SmokeConstants.SMOOTH_MS, SmokeConstants.MESSAGE)
        gain.m_set_gain_db(SmokeConstants.GAIN_DB)
        cap.m_set_cap_db(SmokeConstants.CAP_DB)
        for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
            blk = clip[idx : idx + SmokeConstants.BLOCK]
            gain.m_process_inplace(blk, blk.shape[0])
            cap.m_process_inplace(blk, blk.shape[0])
        assert np.isfinite(clip).all()
        assert (
            float(np.max(np.abs(clip)))
            <= DspUnitConverter.s_DbToLinear(SmokeConstants.CAP_DB) + 1e-3
        )
        assert math.isfinite(HeadroomMeter.s_HeadroomDb(clip, clip.shape[0]))

    def test_safety_limiter_on_boosted_vocal(self) -> None:
        clip = (SmokeSignals.vocal().copy() * DspUnitConverter.s_DbToLinear(18.0)).astype(
            np.float32
        )
        limiter = SafetyLimiter(sample_rate=SmokeConstants.RATE, ceiling_db=-1.0)
        for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
            blk = clip[idx : idx + SmokeConstants.BLOCK]
            assert limiter.m_process_inplace(blk, blk.shape[0]) is True
        assert np.isfinite(clip).all()
        assert limiter.m_get_last_output_true_peak_dbtp() <= -1.0 + 0.05


class TestSmokeNodes:
    """Each implemented node processes real audio."""

    def test_mic_input_removes_dc(self) -> None:
        clip = SampleAudio.with_dc(SmokeSignals.vocal())
        out = _run_blocks(MicInputNode(sample_rate=SmokeConstants.RATE), clip)
        assert np.isfinite(out).all()
        assert abs(float(np.mean(out[SmokeConstants.RATE :]))) < abs(float(np.mean(clip)))

    def test_virtual_output_bounded_with_boost(self) -> None:
        node = VirtualOutputNode(sample_rate=SmokeConstants.RATE)
        node.m_set_parameter("gain", 12.0)
        out = _run_blocks(node, SmokeSignals.vocal())
        assert np.isfinite(out).all() and float(np.max(np.abs(out))) <= SmokeConstants.PEAK_LIMIT
        assert node.m_get_clipped_samples() >= 0

    def test_gate_attenuates_and_reports(self) -> None:
        node = NoiseGateNode(sample_rate=SmokeConstants.RATE)
        node.m_set_parameter(GateParamKeys.THRESH, SmokeConstants.GATE_THRESH)
        node.m_set_parameter(GateParamKeys.CLOSE_THRESH, SmokeConstants.GATE_CLOSE)
        clip = SmokeSignals.vocal()
        out = _run_blocks(node, clip)
        assert np.isfinite(out).all() and _rms_db(out) <= _rms_db(clip) + 0.01
        assert "gain_linear" in node.m_get_telemetry().m_to_dict()["custom_metrics"]

    def test_aec_with_reference_reduces_echo(self) -> None:
        ref = SampleAudio.seconds(6.0, 1.0)
        mic = SampleAudio.echo_of(ref)
        with_ref = _run_blocks(EchoCancellationNode(sample_rate=SmokeConstants.RATE), mic, ref)
        without = _run_blocks(EchoCancellationNode(sample_rate=SmokeConstants.RATE), mic)
        tail = slice(-SmokeConstants.RATE, None)
        assert np.isfinite(with_ref).all()
        assert _rms_db(with_ref[tail]) < _rms_db(without[tail]) - 3.0

    def test_passthrough_is_identity_by_default(self) -> None:
        clip = SmokeSignals.vocal()
        out = _run_blocks(PassthroughAudioNode("eq", "eq", sample_rate=SmokeConstants.RATE), clip)
        np.testing.assert_array_equal(out, clip)

    def test_compressor_levels_vocal_and_reports_lufs(self) -> None:
        clip = SmokeSignals.vocal()
        node = CompressorNode(sample_rate=SmokeConstants.RATE)
        out = _run_blocks(node, clip)
        assert np.isfinite(out).all()
        metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert CompressorTelemetryKeys.MOMENTARY_LUFS in metrics
        assert CompressorTelemetryKeys.GAIN_REDUCTION_DB in metrics
        assert float(metrics[CompressorTelemetryKeys.GAIN_REDUCTION_DB]) <= 0.0

    def test_limiter_clamps_boosted_vocal_true_peak(self) -> None:
        clip = (SmokeSignals.vocal().copy() * DspUnitConverter.s_DbToLinear(18.0)).astype(
            np.float32
        )
        node = PeakLimiterNode(sample_rate=SmokeConstants.RATE)
        out = _run_blocks(node, clip)
        assert np.isfinite(out).all()
        metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert float(metrics[LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP]) <= -1.0 + 0.05


class TestSmokeCoreAndGraph:
    """Registry, resolver, and pipeline on real audio."""

    def test_registry_creates_and_runs_every_node(self) -> None:
        registry = NodeRegistry()
        assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
        clip = SmokeSignals.vocal()[: SmokeConstants.RATE]
        for meta in registry.m_list_meta():
            node = registry.m_create(meta.m_node_id, SmokeConstants.RATE).m_get_data()
            out = _run_blocks(node, clip)
            assert out.shape == clip.shape and np.isfinite(out).all(), meta.m_node_id

    def test_implemented_only_v4_chain_runs_real_audio(self) -> None:
        """The --test-env V4 chain input->aec->gate->comp->limiter->output stays bounded."""
        graph = DefaultPipelineCatalog.build_graph(env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        assert graph.m_get_active_plan().m_get_ordered_ids() == SmokeConstants.V4_CHAIN
        for node_id in SmokeConstants.V4_CHAIN:
            node = graph.m_get_node(node_id).m_get_data()
            assert node is not None and node.m_is_implemented(), node_id
        pipe = AudioPipelineService(
            graph_service=graph, sample_rate=SmokeConstants.RATE, buffer_size=SmokeConstants.BLOCK
        )
        clip = SmokeSignals.vocal()[: SmokeConstants.RATE]
        for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
            master = pipe.m_process_block(clip[idx : idx + SmokeConstants.BLOCK].copy())
            samples = master.m_get_master_buffer()
            assert np.isfinite(samples).all()
            assert float(np.max(np.abs(samples))) <= SmokeConstants.PEAK_LIMIT

    def test_loopback_resolver_on_real_node(self) -> None:
        aec = EchoCancellationNode(sample_rate=SmokeConstants.RATE)
        aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, True)
        assert LoopbackTargetResolver.resolve(aec, True).should_run is True

    def test_pipeline_all_audition_modes(self) -> None:
        graph = DefaultPipelineCatalog.build_default_graph()
        pipe = AudioPipelineService(
            graph_service=graph, sample_rate=SmokeConstants.RATE, buffer_size=SmokeConstants.BLOCK
        )
        clip = SmokeSignals.vocal()[: SmokeConstants.RATE]
        selections = (
            AuditionSelection(),
            AuditionSelection.s_FromNodeIds((NodeIds.INPUT,)),
            AuditionSelection.s_FromNodeIds((NodeIds.GATE,)),
            AuditionSelection.s_FromNodeIds(
                (NodeIds.GATE, NodeIds.OUTPUT), AuditionMode.MULTI_SUBCHAIN
            ),
        )
        for selection in selections:
            pipe.m_set_audition_selection(selection)
            for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                out = pipe.m_process_block(clip[idx : idx + SmokeConstants.BLOCK].copy())
                assert (
                    np.isfinite(out.m_get_master_buffer()).all()
                    and np.isfinite(out.m_get_monitor_buffer()).all()
                )
