"""Multi-module integration smokes on the real vocal sample: pipeline, CLI chain equivalence, app
settings, determinism.
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from scipy.io import wavfile

from main import DefaultPipelineCatalog
from src.config.environment import RuntimeEnvironmentMode
from src.config.schema import DefaultSettingsFactory
from src.dsp_cli.constants import CliExitCode
from src.dsp_cli.runner import NodeCliRunner
from src.dsp_core import NodeIds
from src.dsp_graph import AudioPipelineService
from src.dsp_math import LevelMeter
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.sample_audio import SampleAudio, SampleAudioConstants

pytestmark = pytest.mark.integration


class IntegrationConstants:
    """Geometry and tolerances."""

    BLOCK: int = SampleAudioConstants.BLOCK
    RATE: int = SampleAudioConstants.RATE
    SECONDS: float = 6.0
    OFFSET_S: float = 1.0
    REF_OFFSET_S: float = 9.0
    ECHO_MIX: float = 1.0
    CHAIN_ATOL: float = 1e-5
    PEAK_LIMIT: float = 1.0
    MIC_TRIM_DB: float = 3.0
    OUT_GAIN_DB: float = 2.0
    GATE_THRESH: float = -38.0
    GATE_CLOSE: float = -48.0
    COMP_WHISPER_BOOST_DB: float = 8.0
    COMP_YELL_TAME_PCT: float = 70.0
    COMP_TARGET_VOL_DB: float = -3.0
    LIMITER_CEILING_DB: float = -2.0
    LIMITER_RELEASE_MS: float = 60.0
    NODE_FLAGS: tuple = (
        (NodeIds.INPUT, MicInputNode, IoNodeParamKeys),
        (NodeIds.AEC, EchoCancellationNode, AecParamKeys),
        (NodeIds.GATE, NoiseGateNode, GateParamKeys),
        (NodeIds.COMP, CompressorNode, CompressorParamKeys),
        (NodeIds.LIMITER, PeakLimiterNode, LimiterParamKeys),
        (NodeIds.OUTPUT, VirtualOutputNode, IoNodeParamKeys),
    )


class Scenario:
    """Builds the shared near-end, reference, and microphone signals."""

    @classmethod
    def near(cls) -> np.ndarray:
        return SampleAudio.seconds(IntegrationConstants.SECONDS, IntegrationConstants.OFFSET_S)

    @classmethod
    def reference(cls) -> np.ndarray:
        return SampleAudio.seconds(IntegrationConstants.SECONDS, IntegrationConstants.REF_OFFSET_S)

    @classmethod
    def mic(cls) -> np.ndarray:
        near = cls.near()
        echo = SampleAudio.echo_of(cls.reference())
        n = min(near.shape[0], echo.shape[0])
        return (0.5 * near[:n] + IntegrationConstants.ECHO_MIX * echo[:n]).astype(np.float32)


def _run_node(node: Any, signal: np.ndarray, ref: np.ndarray | None = None) -> np.ndarray:
    out = np.zeros_like(signal)
    for idx in range(0, signal.shape[0], IntegrationConstants.BLOCK):
        if ref is not None:
            node.m_set_reference_buffer(ref[idx : idx + IntegrationConstants.BLOCK].copy(), True)
        out[idx : idx + IntegrationConstants.BLOCK] = node.m_process(
            signal[idx : idx + IntegrationConstants.BLOCK].copy()
        )
    return out


def _run_pipeline(mode: RuntimeEnvironmentMode, mic: np.ndarray, ref: np.ndarray) -> tuple:
    graph = DefaultPipelineCatalog.build_graph(env_mode=mode)
    pipe = AudioPipelineService(
        graph_service=graph,
        sample_rate=IntegrationConstants.RATE,
        buffer_size=IntegrationConstants.BLOCK,
    )
    master = np.zeros_like(mic)
    for idx in range(0, mic.shape[0], IntegrationConstants.BLOCK):
        out = pipe.process_block(
            mic[idx : idx + IntegrationConstants.BLOCK].copy(),
            ref[idx : idx + IntegrationConstants.BLOCK].copy(),
            True,
        )
        master[idx : idx + IntegrationConstants.BLOCK] = out.get_master_buffer()
    return master, graph


class TestFullPipeline:
    """The default graph on real audio with a far-end reference."""

    def test_full_workstation_pipeline_is_finite_bounded_and_deterministic(self) -> None:
        mic, ref = Scenario.mic(), Scenario.reference()[: Scenario.mic().shape[0]]
        first, graph = _run_pipeline(RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref)
        second, _ = _run_pipeline(RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref)
        assert (
            np.isfinite(first).all()
            and float(np.max(np.abs(first))) <= IntegrationConstants.PEAK_LIMIT
        )
        np.testing.assert_array_equal(first, second)
        assert LevelMeter.s_Rms(first, np.float64) > 0.0
        for node in graph.get_all_nodes():
            assert isinstance(node.m_get_telemetry().m_to_dict(), dict)

    def test_implemented_only_pipeline_matches_node_chain_in_process(self) -> None:
        mic, ref = Scenario.mic(), Scenario.reference()[: Scenario.mic().shape[0]]
        pipeline_out, _ = _run_pipeline(RuntimeEnvironmentMode.IMPLEMENTED_ONLY, mic, ref)
        chain = _run_node(MicInputNode(sample_rate=IntegrationConstants.RATE), mic)
        chain = _run_node(EchoCancellationNode(sample_rate=IntegrationConstants.RATE), chain, ref)
        chain = _run_node(NoiseGateNode(sample_rate=IntegrationConstants.RATE), chain)
        chain = _run_node(CompressorNode(sample_rate=IntegrationConstants.RATE), chain)
        chain = _run_node(PeakLimiterNode(sample_rate=IntegrationConstants.RATE), chain)
        chain = _run_node(VirtualOutputNode(sample_rate=IntegrationConstants.RATE), chain)
        np.testing.assert_allclose(pipeline_out, chain, atol=IntegrationConstants.CHAIN_ATOL)


class TestCliChainEquivalence:
    """Running the nodes through the offline CLI equals running them in process."""

    @classmethod
    def _chain_params(cls) -> dict:
        """Per-node payloads shared by the CLI run and the in-process chain (single source)."""
        return {
            NodeIds.INPUT: {IoNodeParamKeys.TRIM: IntegrationConstants.MIC_TRIM_DB},
            NodeIds.GATE: {
                GateParamKeys.THRESH: IntegrationConstants.GATE_THRESH,
                GateParamKeys.CLOSE_THRESH: IntegrationConstants.GATE_CLOSE,
            },
            NodeIds.COMP: {
                CompressorParamKeys.WHISPER_BOOST: IntegrationConstants.COMP_WHISPER_BOOST_DB,
                CompressorParamKeys.YELL_TAME: IntegrationConstants.COMP_YELL_TAME_PCT,
                CompressorParamKeys.TARGET_VOL: IntegrationConstants.COMP_TARGET_VOL_DB,
            },
            NodeIds.LIMITER: {
                LimiterParamKeys.CEILING: IntegrationConstants.LIMITER_CEILING_DB,
                LimiterParamKeys.RELEASE: IntegrationConstants.LIMITER_RELEASE_MS,
            },
            NodeIds.OUTPUT: {IoNodeParamKeys.GAIN: IntegrationConstants.OUT_GAIN_DB},
        }

    @classmethod
    def _configured(cls, node_class: type, params: dict) -> Any:
        """Build one node and apply its settings in the same order the CLI applies them."""
        node = node_class(sample_rate=IntegrationConstants.RATE)
        for key, value in params.items():
            assert node.m_set_parameter(key, value).m_is_ok(), key
        return node

    def test_cli_chain_equals_in_process_chain(self, tmp_path: Path) -> None:
        mic, ref = Scenario.mic(), Scenario.reference()[: Scenario.mic().shape[0]]
        params = self._chain_params()
        # in process: the whole implemented-only chain including comp and limiter
        expected = _run_node(self._configured(MicInputNode, params[NodeIds.INPUT]), mic)
        expected = _run_node(
            EchoCancellationNode(sample_rate=IntegrationConstants.RATE), expected, ref
        )
        expected = _run_node(self._configured(NoiseGateNode, params[NodeIds.GATE]), expected)
        expected = _run_node(self._configured(CompressorNode, params[NodeIds.COMP]), expected)
        expected = _run_node(self._configured(PeakLimiterNode, params[NodeIds.LIMITER]), expected)
        expected = _run_node(self._configured(VirtualOutputNode, params[NodeIds.OUTPUT]), expected)
        # through the CLI, one node at a time
        ref_wav = SampleAudio.write_wav(tmp_path / "ref.wav", ref)
        current = SampleAudio.write_wav(tmp_path / "stage0.wav", mic)
        for step, (node_id, node_class, keys) in enumerate(
            IntegrationConstants.NODE_FLAGS, start=1
        ):
            out = tmp_path / f"stage{step}.wav"
            args = ["-i", str(current), "-o", str(out)]
            if node_id in params:
                settings = tmp_path / f"{node_id}.json"
                settings.write_text(json.dumps(params[node_id]))
                args += ["-p", str(settings)]
            if node_id == NodeIds.AEC:
                args += ["-r", str(ref_wav)]
            assert NodeCliRunner.run(node_class, args, keys) == CliExitCode.OK.value
            current = out
        _, got = wavfile.read(str(current))
        np.testing.assert_allclose(got, expected, atol=IntegrationConstants.CHAIN_ATOL)


class TestAppSettingsAcceptedByCli:
    """The settings structure the app persists is accepted by every node's CLI."""

    def test_default_app_settings_run_every_node(self, tmp_path: Path) -> None:
        nodes = DefaultSettingsFactory.create_default_nodes()
        app = tmp_path / "settings.json"
        app.write_text(
            json.dumps(
                {
                    "schema_version": 3,
                    "nodes": {nid: model.to_dict() for nid, model in nodes.items()},
                }
            )
        )
        wav = SampleAudio.write_wav(
            tmp_path / "in.wav", SampleAudio.seconds(0.5, IntegrationConstants.OFFSET_S)
        )
        ref = SampleAudio.write_wav(
            tmp_path / "ref.wav", SampleAudio.seconds(0.5, IntegrationConstants.REF_OFFSET_S)
        )
        for node_id, node_class, keys in IntegrationConstants.NODE_FLAGS:
            out = tmp_path / f"{node_id}.wav"
            args = ["-i", str(wav), "-o", str(out), "-p", str(app)]
            if node_id == NodeIds.AEC:
                args += ["-r", str(ref)]
            assert NodeCliRunner.run(node_class, args, keys) == CliExitCode.OK.value, node_id
            _, data = wavfile.read(str(out))
            assert np.isfinite(data).all()
