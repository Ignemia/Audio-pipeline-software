"""Deterministic golden-vector generation for DSP primitives and implemented nodes (refactor stage
S0).
"""

import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_math import (
    BiquadSosCascade,
    CircularDelayLine,
    DcBlockerFilter,
    DspUnitConverter,
    ParameterSmoother,
    StftFrameProcessor,
)
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.gate import NoiseGateNode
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
    MIC_TRIM_DB: float = 6.0
    OUT_GAIN_DB: float = 3.0
    DELAY_SAMPLES: int = 300
    DELAY_CAPACITY: int = 2048
    SOS_ROW: tuple = (0.2, 0.4, 0.2, 1.0, -0.3, 0.1)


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
                node.set_reference_buffer(ref[idx : idx + blk], True)
            out[idx : idx + blk] = node.process(signal[idx : idx + blk].copy())
        return out

    @classmethod
    def _telemetry_arrays(cls, case: str, node: Any) -> dict:
        """Collect numeric, non-timing telemetry custom metrics as 1-element arrays."""
        metrics = node.get_telemetry().to_dict().get("custom_metrics", {})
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
            [DspUnitConverter.db_to_linear(d) for d in db_grid], dtype=np.float64
        )
        lin_grid = np.array(
            [0.0, 1e-13, 1e-9, 1e-6, 1e-3, 0.1, 0.5, 1.0, 2.0, -0.25], dtype=np.float64
        )
        cases["prim_linear_to_db"] = np.array(
            [DspUnitConverter.linear_to_db(v) for v in lin_grid], dtype=np.float64
        )
        cases["prim_ms_to_coeff"] = np.array(
            [
                DspUnitConverter.time_ms_to_coeff(ms, sr)
                for ms in (0.5, 1.0, 5.0, 15.0, 60.0, 250.0)
            ],
            dtype=np.float64,
        )
        smoother = ParameterSmoother(initial_value=1.0, sample_rate=sr, smooth_ms=5.0)
        smoother.set_target(0.25)
        ramp = np.zeros(n, dtype=np.float32)
        smoother.fill_ramp(ramp, n)
        cases["prim_parameter_smoother"] = ramp
        dc = DcBlockerFilter(sample_rate=sr)
        dc_out = np.zeros(n, dtype=np.float32)
        dc.process_into(GoldenSignalFactory.dc_offset_noise(n), dc_out)
        cases["prim_dc_blocker"] = dc_out
        cascade = BiquadSosCascade()
        cascade.set_sos(np.array([GoldenConstants.SOS_ROW], dtype=np.float64))
        sos_out = np.zeros(n, dtype=np.float32)
        cascade.process_into(GoldenSignalFactory.vocal_like(n), sos_out)
        cases["prim_sos_cascade"] = sos_out
        delay = CircularDelayLine(max_delay_samples=GoldenConstants.DELAY_CAPACITY)
        delay_out = np.zeros(GoldenConstants.BLOCK, dtype=np.float32)
        sig = GoldenSignalFactory.vocal_like(n)
        acc: list = []
        for idx in range(0, n, GoldenConstants.BLOCK):
            delay.write_and_read(
                sig[idx : idx + GoldenConstants.BLOCK], delay_out, GoldenConstants.DELAY_SAMPLES
            )
            acc.append(delay_out.copy())
        cases["prim_delay_line"] = np.concatenate(acc)
        stft = StftFrameProcessor()
        hop = stft.get_hop_size()
        recon = np.zeros(hop, dtype=np.float32)
        spec_mag: list = []
        recon_acc: list = []
        for idx in range(0, n - hop + 1, hop):
            spec = stft.analyze_block(sig[idx : idx + hop])
            spec_mag.append(np.abs(spec).astype(np.float32))
            stft.synthesize_block(spec, recon)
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
        mic_node.set_parameter("trim", GoldenConstants.MIC_TRIM_DB)
        cases[prefix + GoldenConstants.MIC_CASE] = cls._run_node_blocks(
            mic_node, GoldenSignalFactory.dc_offset_noise(n)
        )
        cases.update(cls._telemetry_arrays(GoldenConstants.MIC_CASE, mic_node))

        out_node = VirtualOutputNode(sample_rate=sr)
        out_node.set_parameter("gain", GoldenConstants.OUT_GAIN_DB)
        cases[prefix + GoldenConstants.OUT_CASE] = cls._run_node_blocks(
            out_node, GoldenSignalFactory.dc_offset_noise(n)
        )
        cases.update(cls._telemetry_arrays(GoldenConstants.OUT_CASE, out_node))

        noise = GoldenSignalFactory.dc_offset_noise(n)
        mic_v = MicInputNode(sample_rate=sr)
        mic_v.set_parameter("trim", GoldenConstants.MIC_VARIANT_TRIM_DB)
        mic_v.set_parameter("phaseInvert", True)
        mic_v.set_parameter("dcBlock", False)
        cases[prefix + GoldenConstants.MIC_VARIANT_CASE] = cls._run_node_blocks(mic_v, noise)
        cases.update(cls._telemetry_arrays(GoldenConstants.MIC_VARIANT_CASE, mic_v))

        out_v = VirtualOutputNode(sample_rate=sr)
        out_v.set_parameter("gain", GoldenConstants.OUT_VARIANT_GAIN_DB)
        out_v.set_parameter("outputCap", GoldenConstants.OUT_VARIANT_CAP_DB)
        cases[prefix + GoldenConstants.OUT_VARIANT_CASE] = cls._run_node_blocks(out_v, noise)
        cases.update(cls._telemetry_arrays(GoldenConstants.OUT_VARIANT_CASE, out_v))

        pass_trim = PassthroughAudioNode(node_id="comp", name="Compressor", sample_rate=sr)
        pass_trim.set_parameter("trim", GoldenConstants.PASS_TRIM_DB)
        pass_trim.set_parameter("phaseInvert", True)
        cases[prefix + GoldenConstants.PASS_TRIM_CASE] = cls._run_node_blocks(pass_trim, noise)

        pass_out = PassthroughAudioNode(node_id="output", name="Virtual Output", sample_rate=sr)
        pass_out.set_parameter("gain", GoldenConstants.PASS_OUT_GAIN_DB)
        pass_out.set_parameter("outputCap", GoldenConstants.PASS_OUT_CAP_DB)
        cases[prefix + GoldenConstants.PASS_OUT_CASE] = cls._run_node_blocks(pass_out, noise)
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
    def load(cls) -> dict:
        """Load the archive into a plain dict."""
        with np.load(cls.path()) as data:
            return {key: data[key] for key in data.files}


class GoldenRecorderCli:
    """Command-line entry: python -m tests.golden.golden_vectors --record."""

    @classmethod
    def run(cls, argv: list) -> int:
        """Record when asked; return process exit code."""
        if GoldenConstants.ARG_RECORD in argv:
            count = GoldenVectorStore.record()
            sys.stdout.write(f"recorded {count} golden cases to {GoldenVectorStore.path()}\n")
            return 0
        sys.stdout.write("usage: python -m tests.golden.golden_vectors --record\n")
        return 1


if __name__ == "__main__":
    sys.exit(GoldenRecorderCli.run(sys.argv[1:]))
