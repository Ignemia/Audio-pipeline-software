"""Geometry, parameter values, and tolerances for integration tests."""

from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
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
    # (node id, class, parameter keys) of every node of the default chain, in its order there.
    NODE_FLAGS: tuple[tuple[str, type, type], ...] = tuple(
        (entry.m_meta.m_node_id, entry.m_node_class, entry.m_meta.m_param_keys or object)
        for entry in sorted(
            (one for one in DefaultNodeCatalog.s_Entries() if not one.m_meta.m_optional),
            key=lambda one: one.m_meta.m_default_order or 0,
        )
    )
