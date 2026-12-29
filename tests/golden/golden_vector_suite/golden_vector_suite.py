"""Runs every golden case and returns a flat name -> ndarray mapping."""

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
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseParamKeys
from src.dsp_nodes.eq import EqNode
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.golden.golden_constants import GoldenConstants
from tests.golden.golden_signal_factory import GoldenSignalFactory
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class GoldenVectorSuite:
    """Runs every golden case and returns a flat name -> ndarray mapping."""

    @staticmethod
    def c_RunNodeBlocks(
        node: Any, signal: np.ndarray, ref: np.ndarray | None = None
    ) -> np.ndarray:
        """Feed signal through node in fixed blocks, optionally supplying reference first."""
        try:
            out = np.zeros(len(signal), dtype=np.float32)
            blk = GoldenConstants.BLOCK
            for idx in range(0, len(signal) - blk + 1, blk):
                if ref is not None:
                    node.m_set_reference_buffer(ref[idx : idx + blk], True)
                out[idx : idx + blk] = node.m_process(signal[idx : idx + blk].copy())
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_TelemetryArrays(case: str, node: Any) -> dict[str, np.ndarray]:
        """Collect numeric, non-timing telemetry custom metrics as 1-element arrays."""
        try:
            metrics = node.m_get_telemetry().m_to_dict().get("custom_metrics", {})
            result: dict[str, np.ndarray] = {}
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
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_PrimitiveCases() -> dict[str, np.ndarray]:
        """Golden outputs for shared primitives."""
        try:
            n = GoldenConstants.PRIM_SAMPLES
            sr = GoldenConstants.SAMPLE_RATE
            cases: dict[str, np.ndarray] = {}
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
            dc.m_process_into(GoldenSignalFactory.s_DcOffsetNoise(n), dc_out)
            cases["prim_dc_blocker"] = dc_out
            cascade = BiquadSosCascade()
            cascade.m_set_sos(np.array([GoldenConstants.SOS_ROW], dtype=np.float64))
            sos_out = np.zeros(n, dtype=np.float32)
            cascade.m_process_into(GoldenSignalFactory.s_VocalLike(n), sos_out)
            cases["prim_sos_cascade"] = sos_out
            delay = CircularDelayLine(max_delay_samples=GoldenConstants.DELAY_CAPACITY)
            delay_out = np.zeros(GoldenConstants.BLOCK, dtype=np.float32)
            sig = GoldenSignalFactory.s_VocalLike(n)
            acc: list[np.ndarray] = []
            for idx in range(0, n, GoldenConstants.BLOCK):
                delay.m_write_and_read(
                    sig[idx : idx + GoldenConstants.BLOCK],
                    delay_out,
                    GoldenConstants.DELAY_SAMPLES,
                )
                acc.append(delay_out.copy())
            cases["prim_delay_line"] = np.concatenate(acc)
            stft = StftFrameProcessor()
            hop = stft.m_get_hop_size()
            recon = np.zeros(hop, dtype=np.float32)
            spec_mag: list[np.ndarray] = []
            recon_acc: list[np.ndarray] = []
            for idx in range(0, n - hop + 1, hop):
                spec = stft.m_analyze_block(sig[idx : idx + hop])
                spec_mag.append(np.abs(spec).astype(np.float32))
                stft.m_synthesize_block(spec, recon)
                recon_acc.append(recon.copy())
            cases["prim_stft_magnitude"] = np.concatenate(spec_mag)
            cases["prim_stft_recon"] = np.concatenate(recon_acc)
            return cases
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_NodeCases() -> dict[str, np.ndarray]:
        """Golden outputs and telemetry for implemented nodes."""
        try:
            n = GoldenConstants.NODE_SAMPLES
            sr = GoldenConstants.SAMPLE_RATE
            cases: dict[str, np.ndarray] = {}
            prefix = GoldenConstants.OUT_PREFIX
            vocal = GoldenSignalFactory.s_VocalLike(n)

            gate = NoiseGateNode(sample_rate=sr)
            cases[prefix + GoldenConstants.GATE_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                gate, vocal
            )
            cases.update(GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.GATE_CASE, gate))

            ref = GoldenSignalFactory.s_VocalLike(n, seed=GoldenConstants.SEED + 3)
            mic = GoldenSignalFactory.s_EchoOf(ref)
            aec = EchoCancellationNode(sample_rate=sr)
            cases[prefix + GoldenConstants.AEC_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                aec, mic, ref
            )
            cases.update(GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.AEC_CASE, aec))

            mic_node = MicInputNode(sample_rate=sr)
            mic_node.m_set_parameter("trim", GoldenConstants.MIC_TRIM_DB)
            cases[prefix + GoldenConstants.MIC_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                mic_node, GoldenSignalFactory.s_DcOffsetNoise(n)
            )
            cases.update(GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.MIC_CASE, mic_node))

            out_node = VirtualOutputNode(sample_rate=sr)
            out_node.m_set_parameter("gain", GoldenConstants.OUT_GAIN_DB)
            cases[prefix + GoldenConstants.OUT_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                out_node, GoldenSignalFactory.s_DcOffsetNoise(n)
            )
            cases.update(GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.OUT_CASE, out_node))

            noise = GoldenSignalFactory.s_DcOffsetNoise(n)
            mic_v = MicInputNode(sample_rate=sr)
            mic_v.m_set_parameter("trim", GoldenConstants.MIC_VARIANT_TRIM_DB)
            mic_v.m_set_parameter("phaseInvert", True)
            mic_v.m_set_parameter("dcBlock", False)
            cases[prefix + GoldenConstants.MIC_VARIANT_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                mic_v, noise
            )
            cases.update(
                GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.MIC_VARIANT_CASE, mic_v)
            )

            out_v = VirtualOutputNode(sample_rate=sr)
            out_v.m_set_parameter("gain", GoldenConstants.OUT_VARIANT_GAIN_DB)
            out_v.m_set_parameter("outputCap", GoldenConstants.OUT_VARIANT_CAP_DB)
            cases[prefix + GoldenConstants.OUT_VARIANT_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                out_v, noise
            )
            cases.update(
                GoldenVectorSuite.c_TelemetryArrays(GoldenConstants.OUT_VARIANT_CASE, out_v)
            )

            pass_trim = PassthroughAudioNode(node_id="comp", name="Compressor", sample_rate=sr)
            pass_trim.m_set_parameter("trim", GoldenConstants.PASS_TRIM_DB)
            pass_trim.m_set_parameter("phaseInvert", True)
            cases[prefix + GoldenConstants.PASS_TRIM_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                pass_trim, noise
            )

            pass_out = PassthroughAudioNode(
                node_id="output", name="Virtual Output", sample_rate=sr
            )
            pass_out.m_set_parameter("trim", GoldenConstants.PASS_OUT_GAIN_DB)
            pass_out.m_set_parameter("outputCap", GoldenConstants.PASS_OUT_CAP_DB)
            cases[prefix + GoldenConstants.PASS_OUT_CASE] = GoldenVectorSuite.c_RunNodeBlocks(
                pass_out, noise
            )

            cases.update(GoldenVectorSuite.s_DynamicsCases())
            cases.update(GoldenVectorSuite.s_HighPassCases())
            cases.update(GoldenVectorSuite.s_SpeechGateCases())
            cases.update(GoldenVectorSuite.s_DenoiseCases())
            cases.update(GoldenVectorSuite.s_EqCases())
            return cases
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ApplyStaticParams(node: Any, params: dict) -> Any:
        """Apply every case setting before the first block; raise on any rejected key."""
        try:
            for key, value in params.items():
                result = node.m_set_parameter(key, value)
                if result.m_is_err():
                    raise ValueError(f"golden case rejected '{key}': {result.m_get_message()}")
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CaseArrays(name: str, node: Any, signal: np.ndarray) -> dict[str, np.ndarray]:
        """Render one dynamics case and return its output plus telemetry arrays."""
        try:
            arrays = {
                GoldenConstants.OUT_PREFIX + name: GoldenVectorSuite.c_RunNodeBlocks(
                    node, signal
                ),
            }
            arrays.update(GoldenVectorSuite.c_TelemetryArrays(name, node))
            return arrays
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DynamicsCases() -> dict[str, np.ndarray]:
        """Golden outputs and telemetry for CompressorNode and PeakLimiterNode."""
        try:
            sr = GoldenConstants.SAMPLE_RATE
            bursts = GoldenSignalFactory.s_DynamicsBursts(GoldenConstants.NODE_SAMPLES)
            cases: dict[str, np.ndarray] = {}

            comp_basic = GoldenVectorSuite.c_ApplyStaticParams(
                CompressorNode(sample_rate=sr), GoldenConstants.COMP_BASIC_PARAMS
            )
            cases.update(
                GoldenVectorSuite.c_CaseArrays(
                    GoldenConstants.COMP_BASIC_CASE, comp_basic, bursts
                )
            )

            comp_adv = CompressorNode(sample_rate=sr)
            comp_adv.m_set_config_mode(NodeConfigMode.ADVANCED)
            GoldenVectorSuite.c_ApplyStaticParams(comp_adv, GoldenConstants.COMP_ADV_PARAMS)
            cases.update(
                GoldenVectorSuite.c_CaseArrays(GoldenConstants.COMP_ADV_CASE, comp_adv, bursts)
            )

            limiter_fast = GoldenVectorSuite.c_ApplyStaticParams(
                PeakLimiterNode(sample_rate=sr), GoldenConstants.LIMITER_FAST_PARAMS
            )
            cases.update(
                GoldenVectorSuite.c_CaseArrays(
                    GoldenConstants.LIMITER_FAST_CASE, limiter_fast, bursts
                )
            )

            limiter_smooth = GoldenVectorSuite.c_ApplyStaticParams(
                PeakLimiterNode(sample_rate=sr), GoldenConstants.LIMITER_SMOOTH_PARAMS
            )
            cases.update(
                GoldenVectorSuite.c_CaseArrays(
                    GoldenConstants.LIMITER_SMOOTH_CASE, limiter_smooth, bursts
                )
            )
            return cases
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SpeechGateCases() -> dict[str, np.ndarray]:
        """Golden output of the inline speech_gate on the heuristic runner (append-only)."""
        try:
            seg = GoldenConstants.SPEECH_GATE_SEGMENT
            vocal = GoldenSignalFactory.s_VocalLike(GoldenConstants.NODE_SAMPLES)[:seg]
            signal = np.concatenate([vocal, np.zeros(seg, dtype=np.float32), vocal])
            node = SpeechGateNode(sample_rate=GoldenConstants.SAMPLE_RATE)
            backend = {
                GoldenConstants.SPEECH_GATE_BACKEND_KEY: GoldenConstants.SPEECH_GATE_BACKEND_VALUE
            }
            GoldenVectorSuite.c_ApplyStaticParams(node, backend)
            out = GoldenVectorSuite.c_RunNodeBlocks(node, signal.astype(np.float32))
            return {GoldenConstants.OUT_PREFIX + GoldenConstants.SPEECH_GATE_CASE: out}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DenoiseCases() -> dict[str, np.ndarray]:
        """Golden output of the denoise node around a synthetic engine (append-only)."""
        try:
            engine = FakeDenoiseEngine(gain=GoldenConstants.DENOISE_ENGINE_GAIN)
            node = DenoiseHarness.s_Make(
                FakeDenoiseEngineFactory(engine),
                {
                    DenoiseParamKeys.LIMIT: GoldenConstants.DENOISE_LIMIT_DB,
                    DenoiseParamKeys.STABILITY_MS: DenoiseConstants.MIN_STABILITY_MS,
                },
            )
            vocal = GoldenSignalFactory.s_VocalLike(GoldenConstants.NODE_SAMPLES)
            out = GoldenVectorSuite.c_RunNodeBlocks(node, vocal)
            return {GoldenConstants.OUT_PREFIX + GoldenConstants.DENOISE_CASE: out}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_HighPassCases() -> dict[str, np.ndarray]:
        """Golden outputs and telemetry for HighPassFilterNode (three presets, Q=2 @ 24 dB/oct)."""
        try:
            sr = GoldenConstants.SAMPLE_RATE
            vocal = GoldenSignalFactory.s_VocalLike(GoldenConstants.NODE_SAMPLES)
            cases: dict[str, np.ndarray] = {}
            for preset_id in GoldenConstants.HPF_PRESET_IDS:
                node = GoldenVectorSuite.c_ApplyStaticParams(
                    HighPassFilterNode(sample_rate=sr), GoldenConstants.HPF_PRESETS[preset_id]
                )
                name = GoldenConstants.HPF_PRESET_CASE_PREFIX + preset_id
                cases.update(GoldenVectorSuite.c_CaseArrays(name, node, vocal))
            resonant = HighPassFilterNode(sample_rate=sr)
            resonant.m_set_config_mode(NodeConfigMode.ADVANCED)
            GoldenVectorSuite.c_ApplyStaticParams(resonant, GoldenConstants.HPF_RESONANT_PARAMS)
            cases.update(
                GoldenVectorSuite.c_CaseArrays(GoldenConstants.HPF_RESONANT_CASE, resonant, vocal)
            )
            return cases
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EqCases() -> dict[str, np.ndarray]:
        """Golden outputs and telemetry for the eq node, designed in place (no worker)."""
        try:
            vocal = GoldenSignalFactory.s_VocalLike(GoldenConstants.NODE_SAMPLES)
            cases: dict[str, np.ndarray] = {}
            for name, params in GoldenConstants.EQ_CASES.items():
                node = EqNode(sample_rate=GoldenConstants.SAMPLE_RATE)
                node.m_set_config_mode(NodeConfigMode.ADVANCED)
                GoldenVectorSuite.c_ApplyStaticParams(node, params)
                cases.update(GoldenVectorSuite.c_CaseArrays(name, node, vocal))
            return cases
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AllCases() -> dict[str, np.ndarray]:
        """Every golden case, primitives then nodes."""
        try:
            merged = GoldenVectorSuite.s_PrimitiveCases()
            merged.update(GoldenVectorSuite.s_NodeCases())
            return merged
        except Exception:
            raise
        finally:
            pass
