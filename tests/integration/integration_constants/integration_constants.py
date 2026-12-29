"""Geometry, parameter values, and tolerances for integration tests."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

from src.dsp_core import NodeIds
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.denoise import DenoiseParamKeys
from src.dsp_nodes.eq import EqParamKeys
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.highpass import HpfParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys
from src.dsp_nodes.speech_gate import SpeechGateParamKeys
from tests.support import SampleAudioConstants


class IntegrationConstants:
    """Geometry and tolerances."""

    BLOCK: int = SampleAudioConstants.BLOCK
    RATE: int = SampleAudioConstants.RATE
    SECONDS: float = 6.0
    OFFSET_S: float = 1.0
    REF_OFFSET_S: float = 9.0
    ECHO_MIX: float = 1.0
    CHAIN_ATOL: float = 1e-5
    # A curve on the ten default bands, so a missing equalizer changes the chain output.
    EQ_GAINS: tuple[float, ...] = (6.0, 6.0, 0.0, -6.0, -6.0, 0.0, 3.0, 3.0, -6.0, -6.0)
    PEAK_LIMIT: float = 1.0
    # Speech gate run: the near-end voice, then room noise; the spans (s) leave room for the
    # lookahead, the hangover and the release.
    # The open one starts after a pause between two sentences.
    VOICE_MIX: float = 0.5
    PAUSE_SECONDS: float = 2.0
    PAUSE_NOISE_DBFS: float = -50.0
    NOISE_SEED: int = 0
    OPEN_SPAN_S: tuple[float, float] = (4.5, 5.9)
    CLOSED_SPAN_S: tuple[float, float] = (6.75, 8.0)
    MIC_TRIM_DB: float = 3.0
    OUT_GAIN_DB: float = 2.0
    GATE_THRESH: float = -38.0
    GATE_CLOSE: float = -48.0
    HPF_CUTOFF_HZ: float = 110.0
    HPF_SLOPE: str = "24 dB/oct"
    COMP_WHISPER_BOOST_DB: float = 8.0
    COMP_YELL_TAME_PCT: float = 70.0
    COMP_TARGET_VOL_DB: float = -3.0
    LIMITER_CEILING_DB: float = -2.0
    LIMITER_RELEASE_MS: float = 60.0
    PARAM_KEYS: ClassVar[Mapping[str, type]] = MappingProxyType(
        {
            NodeIds.INPUT: IoNodeParamKeys,
            NodeIds.GATE: GateParamKeys,
            NodeIds.AEC: AecParamKeys,
            NodeIds.HPF: HpfParamKeys,
            NodeIds.SPEECH_GATE: SpeechGateParamKeys,
            NodeIds.DENOISE: DenoiseParamKeys,
            NodeIds.EQ: EqParamKeys,
            NodeIds.LIMITER: LimiterParamKeys,
            NodeIds.COMP: CompressorParamKeys,
            NodeIds.OUTPUT: IoNodeParamKeys,
        }
    )
    # (node id, class, parameter keys) of every node of the default chain, in its order there.
    CHAIN_IDS: tuple[str, ...] = DefaultNodeCatalog.s_DefaultChainIds()
    NODE_CLASSES: ClassVar[Mapping[str, type]] = MappingProxyType(
        {entry.m_meta.m_node_id: entry.m_node_class for entry in DefaultNodeCatalog.s_Entries()}
    )
    NODE_FLAGS: tuple[tuple[str, type, type], ...] = tuple(
        zip(
            CHAIN_IDS,
            map(NODE_CLASSES.__getitem__, CHAIN_IDS),
            map(PARAM_KEYS.__getitem__, CHAIN_IDS),
            strict=True,
        )
    )
