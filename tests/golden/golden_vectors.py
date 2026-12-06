"""Deterministic golden-vector generation for DSP primitives and implemented nodes (refactor stage
S0), extended with the Task 12-002B compressor and peak limiter cases.

Existing stored arrays are frozen: ``GoldenVectorStore.append_missing`` merges newly added cases
into the archive and copies every already-stored array through untouched.
"""

import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import NodeConfigMode
from src.dsp_math import (
    BiquadSosCascade,
    CircularDelayLine,
    DcBlockerFilter,
    DspUnitConverter,
    ParameterSmoother,
    StftFrameProcessor,
)
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.compressor import CompressorDetectMode, CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.limiter import LimiterParamKeys, LimiterReactionMode, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class GoldenConstants:
    """Constants for golden-vector geometry, tolerances, and file locations."""

    SAMPLE_RATE: int = 48000
    BLOCK: int = 128
    NODE_SAMPLES: int = 24000
    PRIM_SAMPLES: int = 4096
    SEED: int = 20261202
    REL_TOL: float = 1e-6
    ABS_TOL: float = 1e-7
    TELEMETRY_TOL: float = 1e-4
    STORE_FILE: str = "golden_vectors.npz"
    TELEMETRY_PREFIX: str = "telemetry__"
    OUT_PREFIX: str = "out__"
    SKIP_TELEMETRY_TOKENS: tuple = ("cpu", "time", "latency_us", "per_block")
    ECHO_DELAY_SAMPLES: int = 2400
    ECHO_GAIN: float = 0.5
    GATE_CASE: str = "node_gate"
    AEC_CASE: str = "node_aec"
    MIC_CASE: str = "node_mic_input"
    OUT_CASE: str = "node_virtual_output"
    MIC_VARIANT_CASE: str = "node_mic_input_invert"
    OUT_VARIANT_CASE: str = "node_virtual_output_capped"
    PASS_TRIM_CASE: str = "node_passthrough_trim_invert"
    PASS_OUT_CASE: str = "node_passthrough_output_cap"
    PASS_TRIM_DB: float = 6.0
    PASS_OUT_GAIN_DB: float = 3.0
    PASS_OUT_CAP_DB: float = -6.0
    MIC_VARIANT_TRIM_DB: float = -6.0
    OUT_VARIANT_GAIN_DB: float = -3.0
    OUT_VARIANT_CAP_DB: float = -12.0
    ARG_RECORD: str = "--record"
    ARG_APPEND: str = "--append"
    USAGE: str = "usage: python -m tests.golden.golden_vectors [--record | --append]\n"
    MIC_TRIM_DB: float = 6.0
    OUT_GAIN_DB: float = 3.0
    DELAY_SAMPLES: int = 300
    DELAY_CAPACITY: int = 2048
    SOS_ROW: tuple = (0.2, 0.4, 0.2, 1.0, -0.3, 0.1)

    # Task 12-002B: compressor & peak limiter case names
    COMP_BASIC_CASE: str = "node_comp_basic"
    COMP_ADV_CASE: str = "node_comp_advanced"
    LIMITER_FAST_CASE: str = "node_limiter_fast"
    LIMITER_SMOOTH_CASE: str = "node_limiter_smooth"

    # Task 12-002B: deterministic loud/quiet burst excitation geometry
    BURST_SEED_OFFSET: int = 4
    BURST_TONE_HZ: float = 220.0
    BURST_HARMONIC_WEIGHTS: tuple = (1.0, 0.5, 0.25)
    BURST_SEGMENT_SAMPLES: int = 6000
    BURST_QUIET_DBFS: float = -45.0
    BURST_LOUD_DBFS: float = -6.0
    BURST_TRANSIENT_DBFS: float = 0.0
    BURST_TRANSIENT_SAMPLES: int = 96
    BURST_NOISE_SIGMA: float = 0.002

    # Task 12-002B: compressor case settings (all applied statically, before any block is processed)
    COMP_BASIC_WHISPER_BOOST_DB: float = 8.0
    COMP_BASIC_YELL_TAME_PCT: float = 70.0
    COMP_BASIC_TARGET_VOL_DB: float = -3.0
    COMP_BASIC_KNEE_DB: float = 9.0
    COMP_BASIC_RELEASE_MS: float = 140.0
    COMP_BASIC_SIDECHAIN_HPF_HZ: float = 120.0
    COMP_ADV_THRESH_DB: float = -24.0
    COMP_ADV_RATIO: float = 4.0
    COMP_ADV_KNEE_DB: float = 8.0
    COMP_ADV_ATTACK_MS: float = 8.0
    COMP_ADV_RELEASE_MS: float = 120.0
    COMP_ADV_LOOKAHEAD_MS: float = 1.5
    COMP_ADV_MAKEUP_DB: float = 4.0
    COMP_ADV_RMS_WINDOW_MS: float = 15.0
    COMP_ADV_SIDECHAIN_HPF_HZ: float = 80.0

    # Task 12-002B: limiter case settings (explicit timing triple, so the frozen arrays never
    # depend on the reactionMode preset table or on a mid-stream reconfigure)
    LIMITER_FAST_CEILING_DB: float = -1.0
    LIMITER_FAST_RELEASE_MS: float = 35.0
    LIMITER_FAST_LOOKAHEAD_MS: float = 1.5
    LIMITER_FAST_HOLD_MS: float = 0.5
    LIMITER_SMOOTH_CEILING_DB: float = -3.0
    LIMITER_SMOOTH_RELEASE_MS: float = 90.0
    LIMITER_SMOOTH_LOOKAHEAD_MS: float = 3.0
    LIMITER_SMOOTH_HOLD_MS: float = 1.0

    COMP_BASIC_PARAMS: dict = {
        CompressorParamKeys.WHISPER_BOOST: COMP_BASIC_WHISPER_BOOST_DB,
        CompressorParamKeys.YELL_TAME: COMP_BASIC_YELL_TAME_PCT,
        CompressorParamKeys.TARGET_VOL: COMP_BASIC_TARGET_VOL_DB,
        CompressorParamKeys.KNEE: COMP_BASIC_KNEE_DB,
        CompressorParamKeys.RELEASE: COMP_BASIC_RELEASE_MS,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: COMP_BASIC_SIDECHAIN_HPF_HZ,
        CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
        CompressorParamKeys.AUTO_RELEASE: True,
    }
    COMP_ADV_PARAMS: dict = {
        CompressorParamKeys.THRESH: COMP_ADV_THRESH_DB,
        CompressorParamKeys.RATIO: COMP_ADV_RATIO,
        CompressorParamKeys.KNEE: COMP_ADV_KNEE_DB,
        CompressorParamKeys.ATTACK: COMP_ADV_ATTACK_MS,
        CompressorParamKeys.RELEASE: COMP_ADV_RELEASE_MS,
        CompressorParamKeys.LOOKAHEAD: COMP_ADV_LOOKAHEAD_MS,
        CompressorParamKeys.MAKEUP: COMP_ADV_MAKEUP_DB,
        CompressorParamKeys.RMS_WINDOW_MS: COMP_ADV_RMS_WINDOW_MS,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: COMP_ADV_SIDECHAIN_HPF_HZ,
        CompressorParamKeys.DETECT_MODE: CompressorDetectMode.PEAK.value,
        CompressorParamKeys.AUTO_RELEASE: False,
    }
    LIMITER_FAST_PARAMS: dict = {
        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
        LimiterParamKeys.CEILING: LIMITER_FAST_CEILING_DB,
        LimiterParamKeys.RELEASE: LIMITER_FAST_RELEASE_MS,
        LimiterParamKeys.LOOKAHEAD: LIMITER_FAST_LOOKAHEAD_MS,
        LimiterParamKeys.HOLD_MS: LIMITER_FAST_HOLD_MS,
        LimiterParamKeys.TRUE_PEAK: True,
        LimiterParamKeys.AUTO_RELEASE: True,
    }
    LIMITER_SMOOTH_PARAMS: dict = {
        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
        LimiterParamKeys.CEILING: LIMITER_SMOOTH_CEILING_DB,
        LimiterParamKeys.RELEASE: LIMITER_SMOOTH_RELEASE_MS,
        LimiterParamKeys.LOOKAHEAD: LIMITER_SMOOTH_LOOKAHEAD_MS,
        LimiterParamKeys.HOLD_MS: LIMITER_SMOOTH_HOLD_MS,
        LimiterParamKeys.TRUE_PEAK: False,
        LimiterParamKeys.AUTO_RELEASE: False,
    }


class GoldenSignalFactory:
    """Seeded input signals shared by every golden case."""

    @classmethod
    def vocal_like(cls, length: int, seed: int = GoldenConstants.SEED) -> np.ndarray:
        """Modulated harmonic + noise excitation resembling voiced speech with silent gaps."""
        rng = np.random.default_rng(seed)
        t = np.arange(length, dtype=np.float64) / float(GoldenConstants.SAMPLE_RATE)
        env = np.clip(np.sin(2.0 * math.pi * 1.7 * t), 0.0, 1.0)
        harm = 0.25 * np.sin(2.0 * math.pi * 180.0 * t) + 0.12 * np.sin(2.0 * math.pi * 540.0 * t)
        noise = rng.normal(0.0, 0.01, size=length)
        return (harm * env + noise).astype(np.float32)

    @classmethod
    def dc_offset_noise(cls, length: int, seed: int = GoldenConstants.SEED + 1) -> np.ndarray:
        """White noise with a DC offset, for DC-blocker and clip paths."""
        rng = np.random.default_rng(seed)
        return (0.05 + rng.normal(0.0, 0.3, size=length)).astype(np.float32)

    @classmethod
    def dynamics_bursts(
        cls, length: int, seed: int = GoldenConstants.SEED + GoldenConstants.BURST_SEED_OFFSET
    ) -> np.ndarray:
        """Alternating loud/quiet harmonic bursts with full-scale transients.

        Deterministic excitation for the dynamics cases: every loud segment opens with a short
        digital-full-scale burst so the compressor's downward path and the limiter's brickwall
        True-Peak path are both driven, while the quiet segments exercise the upward lift.
        """
        rng = np.random.default_rng(seed)
        sr = float(GoldenConstants.SAMPLE_RATE)
        t = np.arange(length, dtype=np.float64) / sr
        weights = GoldenConstants.BURST_HARMONIC_WEIGHTS
        tone = np.zeros(length, dtype=np.float64)
        for index, weight in enumerate(weights):
            tone += weight * np.sin(2.0 * math.pi * GoldenConstants.BURST_TONE_HZ * (index + 1) * t)
        tone /= float(sum(weights))

        segment = GoldenConstants.BURST_SEGMENT_SAMPLES
        loud = np.zeros(length, dtype=np.float64)
        for start in range(0, length, 2 * segment):
            loud[start : min(start + segment, length)] = 1.0
        loud_lin = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_LOUD_DBFS)
        quiet_lin = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_QUIET_DBFS)
        signal = tone * (loud * loud_lin + (1.0 - loud) * quiet_lin)
        signal += rng.normal(0.0, GoldenConstants.BURST_NOISE_SIGMA, size=length)

        transient = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_TRANSIENT_DBFS)
        span = GoldenConstants.BURST_TRANSIENT_SAMPLES
        for start in range(0, length, 2 * segment):
            stop = min(start + span, length)
            signal[start:stop] = transient * np.sign(tone[start:stop])
        return signal.astype(np.float32)

    @classmethod
    def echo_of(cls, ref: np.ndarray) -> np.ndarray:
        """Delayed, attenuated copy of ref plus a near-end vocal-like signal."""
        out = np.zeros_like(ref)
        d = GoldenConstants.ECHO_DELAY_SAMPLES
        out[d:] = GoldenConstants.ECHO_GAIN * ref[:-d]
        return (out + 0.3 * cls.vocal_like(len(ref), seed=GoldenConstants.SEED + 2)).astype(
            np.float32
        )


class GoldenVectorSuite:
    """Runs every golden case and returns a flat name -> ndarray mapping."""

    @classmethod
    def _run_node_blocks(
        cls, node: Any, signal: np.ndarray, ref: np.ndarray | None = None
    ) -> np.ndarray:
        """Feed signal through node in fixed blocks, optionally supplying a reference block first.
        """
        out = np.zeros(len(signal), dtype=np.float32)
        blk = GoldenConstants.BLOCK
        for idx in range(0, len(signal) - blk + 1, blk):
            if ref is not None:
                node.m_set_reference_buffer(ref[idx : idx + blk], True)
            out[idx : idx + blk] = node.m_process(signal[idx : idx + blk].copy())
        return out

    @classmethod
    def _telemetry_arrays(cls, case: str, node: Any) -> dict:
        """Collect numeric, non-timing telemetry custom metrics as 1-element arrays."""
        metrics = node.m_get_telemetry().m_to_dict().get("custom_metrics", {})
        result: dict = {}
        for key in sorted(metrics):
            val = metrics[key]
            low = key.lower()
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                continue
            if any(tok in low for tok in GoldenConstants.SKIP_TELEMETRY_TOKENS):
                continue
            result[f"{GoldenConstants.TELEMETRY_PREFIX}{case}__{key}"] = np.array(
                [float(val)], dtype=np.float64
            )
        return result

    @classmethod
    def primitive_cases(cls) -> dict:
        """Golden outputs for shared primitives."""
        n = GoldenConstants.PRIM_SAMPLES
        sr = GoldenConstants.SAMPLE_RATE
        cases: dict = {}
        db_grid = np.arange(-120.0, 24.5, 0.5)
        cases["prim_db_to_linear"] = np.array(
            [DspUnitConverter.s_DbToLinear(d) for d in db_grid], dtype=np.float64
        )
        lin_grid = np.array(
            [0.0, 1e-13, 1e-9, 1e-6, 1e-3, 0.1, 0.5, 1.0, 2.0, -0.25], dtype=np.float64
        )
        cases["prim_linear_to_db"] = np.array(
            [DspUnitConverter.s_LinearToDb(v) for v in lin_grid], dtype=np.float64
        )
        cases["prim_ms_to_coeff"] = np.array(
            [
                DspUnitConverter.s_TimeMsToCoeff(ms, sr)
                for ms in (0.5, 1.0, 5.0, 15.0, 60.0, 250.0)
            ],
            dtype=np.float64,
        )
        smoother = ParameterSmoother(initial_value=1.0, sample_rate=sr, smooth_ms=5.0)
        smoother.m_set_target(0.25)
        ramp = np.zeros(n, dtype=np.float32)
        smoother.m_fill_ramp(ramp, n)
        cases["prim_parameter_smoother"] = ramp
        dc = DcBlockerFilter(sample_rate=sr)
        dc_out = np.zeros(n, dtype=np.float32)
        dc.m_process_into(GoldenSignalFactory.dc_offset_noise(n), dc_out)
        cases["prim_dc_blocker"] = dc_out
        cascade = BiquadSosCascade()
        cascade.m_set_sos(np.array([GoldenConstants.SOS_ROW], dtype=np.float64))
        sos_out = np.zeros(n, dtype=np.float32)
        cascade.m_process_into(GoldenSignalFactory.vocal_like(n), sos_out)
        cases["prim_sos_cascade"] = sos_out
        delay = CircularDelayLine(max_delay_samples=GoldenConstants.DELAY_CAPACITY)
        delay_out = np.zeros(GoldenConstants.BLOCK, dtype=np.float32)
        sig = GoldenSignalFactory.vocal_like(n)
        acc: list = []
        for idx in range(0, n, GoldenConstants.BLOCK):
            delay.m_write_and_read(
                sig[idx : idx + GoldenConstants.BLOCK], delay_out, GoldenConstants.DELAY_SAMPLES
            )
            acc.append(delay_out.copy())
        cases["prim_delay_line"] = np.concatenate(acc)
        stft = StftFrameProcessor()
        hop = stft.m_get_hop_size()
        recon = np.zeros(hop, dtype=np.float32)
        spec_mag: list = []
        recon_acc: list = []
        for idx in range(0, n - hop + 1, hop):
            spec = stft.m_analyze_block(sig[idx : idx + hop])
            spec_mag.append(np.abs(spec).astype(np.float32))
            stft.m_synthesize_block(spec, recon)
            recon_acc.append(recon.copy())
        cases["prim_stft_magnitude"] = np.concatenate(spec_mag)
        cases["prim_stft_recon"] = np.concatenate(recon_acc)
        return cases

    @classmethod
    def node_cases(cls) -> dict:
        """Golden outputs and telemetry for implemented nodes."""
        n = GoldenConstants.NODE_SAMPLES
        sr = GoldenConstants.SAMPLE_RATE
        cases: dict = {}
        prefix = GoldenConstants.OUT_PREFIX
        vocal = GoldenSignalFactory.vocal_like(n)

        gate = NoiseGateNode(sample_rate=sr)
        cases[prefix + GoldenConstants.GATE_CASE] = cls._run_node_blocks(gate, vocal)
        cases.update(cls._telemetry_arrays(GoldenConstants.GATE_CASE, gate))

        ref = GoldenSignalFactory.vocal_like(n, seed=GoldenConstants.SEED + 3)
        mic = GoldenSignalFactory.echo_of(ref)
        aec = EchoCancellationNode(sample_rate=sr)
        cases[prefix + GoldenConstants.AEC_CASE] = cls._run_node_blocks(aec, mic, ref)
        cases.update(cls._telemetry_arrays(GoldenConstants.AEC_CASE, aec))

        mic_node = MicInputNode(sample_rate=sr)
        mic_node.m_set_parameter("trim", GoldenConstants.MIC_TRIM_DB)
        cases[prefix + GoldenConstants.MIC_CASE] = cls._run_node_blocks(
            mic_node, GoldenSignalFactory.dc_offset_noise(n)
        )
        cases.update(cls._telemetry_arrays(GoldenConstants.MIC_CASE, mic_node))

        out_node = VirtualOutputNode(sample_rate=sr)
        out_node.m_set_parameter("gain", GoldenConstants.OUT_GAIN_DB)
        cases[prefix + GoldenConstants.OUT_CASE] = cls._run_node_blocks(
            out_node, GoldenSignalFactory.dc_offset_noise(n)
        )
        cases.update(cls._telemetry_arrays(GoldenConstants.OUT_CASE, out_node))

        noise = GoldenSignalFactory.dc_offset_noise(n)
        mic_v = MicInputNode(sample_rate=sr)
        mic_v.m_set_parameter("trim", GoldenConstants.MIC_VARIANT_TRIM_DB)
        mic_v.m_set_parameter("phaseInvert", True)
        mic_v.m_set_parameter("dcBlock", False)
        cases[prefix + GoldenConstants.MIC_VARIANT_CASE] = cls._run_node_blocks(mic_v, noise)
        cases.update(cls._telemetry_arrays(GoldenConstants.MIC_VARIANT_CASE, mic_v))

        out_v = VirtualOutputNode(sample_rate=sr)
        out_v.m_set_parameter("gain", GoldenConstants.OUT_VARIANT_GAIN_DB)
        out_v.m_set_parameter("outputCap", GoldenConstants.OUT_VARIANT_CAP_DB)
        cases[prefix + GoldenConstants.OUT_VARIANT_CASE] = cls._run_node_blocks(out_v, noise)
        cases.update(cls._telemetry_arrays(GoldenConstants.OUT_VARIANT_CASE, out_v))

        pass_trim = PassthroughAudioNode(node_id="comp", name="Compressor", sample_rate=sr)
        pass_trim.m_set_parameter("trim", GoldenConstants.PASS_TRIM_DB)
        pass_trim.m_set_parameter("phaseInvert", True)
        cases[prefix + GoldenConstants.PASS_TRIM_CASE] = cls._run_node_blocks(pass_trim, noise)

        pass_out = PassthroughAudioNode(node_id="output", name="Virtual Output", sample_rate=sr)
        pass_out.m_set_parameter("gain", GoldenConstants.PASS_OUT_GAIN_DB)
        pass_out.m_set_parameter("outputCap", GoldenConstants.PASS_OUT_CAP_DB)
        cases[prefix + GoldenConstants.PASS_OUT_CASE] = cls._run_node_blocks(pass_out, noise)

        cases.update(cls.dynamics_cases())
        return cases

    @classmethod
    def _apply_static_params(cls, node: Any, params: dict) -> Any:
        """Apply every case setting before the first block; raise on any rejected key."""
        for key, value in params.items():
            result = node.m_set_parameter(key, value)
            if result.m_is_err():
                raise ValueError(f"golden case rejected '{key}': {result.m_get_message()}")
        return node

    @classmethod
    def _case_arrays(cls, name: str, node: Any, signal: np.ndarray) -> dict:
        """Render one dynamics case and return its output plus telemetry arrays."""
        arrays = {
            GoldenConstants.OUT_PREFIX + name: cls._run_node_blocks(node, signal),
        }
        arrays.update(cls._telemetry_arrays(name, node))
        return arrays

    @classmethod
    def dynamics_cases(cls) -> dict:
        """Golden outputs and telemetry for CompressorNode and PeakLimiterNode (Task 12-002B).

        All four cases configure the node completely up front and then stream one deterministic
        burst signal, so the frozen arrays describe steady-state behaviour only (no mid-stream
        reconfigure).
        """
        sr = GoldenConstants.SAMPLE_RATE
        bursts = GoldenSignalFactory.dynamics_bursts(GoldenConstants.NODE_SAMPLES)
        cases: dict = {}

        comp_basic = cls._apply_static_params(
            CompressorNode(sample_rate=sr), GoldenConstants.COMP_BASIC_PARAMS
        )
        cases.update(cls._case_arrays(GoldenConstants.COMP_BASIC_CASE, comp_basic, bursts))

        comp_adv = CompressorNode(sample_rate=sr)
        comp_adv.m_set_config_mode(NodeConfigMode.ADVANCED)
        cls._apply_static_params(comp_adv, GoldenConstants.COMP_ADV_PARAMS)
        cases.update(cls._case_arrays(GoldenConstants.COMP_ADV_CASE, comp_adv, bursts))

        limiter_fast = cls._apply_static_params(
            PeakLimiterNode(sample_rate=sr), GoldenConstants.LIMITER_FAST_PARAMS
        )
        cases.update(cls._case_arrays(GoldenConstants.LIMITER_FAST_CASE, limiter_fast, bursts))

        limiter_smooth = cls._apply_static_params(
            PeakLimiterNode(sample_rate=sr), GoldenConstants.LIMITER_SMOOTH_PARAMS
        )
        cases.update(cls._case_arrays(GoldenConstants.LIMITER_SMOOTH_CASE, limiter_smooth, bursts))
        return cases

    @classmethod
    def all_cases(cls) -> dict:
        """Every golden case, primitives then nodes."""
        merged = cls.primitive_cases()
        merged.update(cls.node_cases())
        return merged


class GoldenVectorStore:
    """Reads and writes the committed golden-vector archive."""

    @classmethod
    def path(cls) -> Path:
        """Absolute path of the archive next to this module."""
        return Path(__file__).resolve().parent / GoldenConstants.STORE_FILE

    @classmethod
    def record(cls) -> int:
        """Regenerate and overwrite the archive; return number of cases stored."""
        cases = GoldenVectorSuite.all_cases()
        np.savez_compressed(cls.path(), **cases)
        return len(cases)

    @classmethod
    def append_missing(cls) -> tuple[int, int]:
        """Merge only cases the archive lacks, copying every stored array through unchanged.

        Returns (number of newly appended arrays, total arrays now stored). This is the safe way
        to grow the safety net: already frozen arrays are never recomputed, so a behaviour drift
        in an existing node can never be silently baked into the baseline.
        """
        stored = cls.load()
        fresh = GoldenVectorSuite.all_cases()
        added = {key: array for key, array in fresh.items() if key not in stored}
        if added:
            merged = dict(stored)
            merged.update(added)
            np.savez_compressed(cls.path(), **merged)
        return len(added), len(stored) + len(added)

    @classmethod
    def load(cls) -> dict:
        """Load the archive into a plain dict."""
        with np.load(cls.path()) as data:
            return {key: data[key] for key in data.files}


class GoldenRecorderCli:
    """Command-line entry: python -m tests.golden.golden_vectors [--record | --append]."""

    @classmethod
    def run(cls, argv: list) -> int:
        """Append or record when asked; return process exit code."""
        if GoldenConstants.ARG_APPEND in argv:
            added, total = GoldenVectorStore.append_missing()
            sys.stdout.write(
                f"appended {added} new golden cases ({total} stored) "
                f"to {GoldenVectorStore.path()}\n"
            )
            return 0
        if GoldenConstants.ARG_RECORD in argv:
            count = GoldenVectorStore.record()
            sys.stdout.write(f"recorded {count} golden cases to {GoldenVectorStore.path()}\n")
            return 0
        sys.stdout.write(GoldenConstants.USAGE)
        return 1


if __name__ == "__main__":
    sys.exit(GoldenRecorderCli.run(sys.argv[1:]))
