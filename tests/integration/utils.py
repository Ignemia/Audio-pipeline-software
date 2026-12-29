"""Helper utilities for running multi-module pipeline integration tests."""

from typing import Any

import numpy as np

from src.app import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_graph import AudioGraphService, AudioPipelineService
from tests.integration.integration_constants import IntegrationConstants


def Integration_Run_Node(
    node: Any, signal: np.ndarray, ref: np.ndarray | None = None
) -> np.ndarray:
    """Process signal blockwise through a single AudioNode."""
    try:
        out = np.zeros_like(signal)
        for idx in range(0, signal.shape[0], IntegrationConstants.BLOCK):
            if ref is not None:
                node.m_set_reference_buffer(
                    ref[idx : idx + IntegrationConstants.BLOCK].copy(), True
                )
            out[idx : idx + IntegrationConstants.BLOCK] = node.m_process(
                signal[idx : idx + IntegrationConstants.BLOCK].copy()
            )
        return out
    except Exception:
        raise
    finally:
        pass


def Integration_Run_Pipeline(
    mode: RuntimeEnvironmentMode,
    mic: np.ndarray,
    ref: np.ndarray,
    settings: dict[str, dict[str, object]] | None = None,
) -> tuple[np.ndarray, AudioGraphService]:
    """Run full pipeline across mic and reference blocks and return (master, graph).

    settings maps a node id to the parameters it gets before the first block.
    """
    try:
        graph = DefaultPipelineCatalog.s_BuildGraph(RuntimeEnvironmentPolicy(mode=mode))
        for node_id, params in (settings or {}).items():
            node = graph.m_get_node(node_id).m_get_data()
            assert node is not None and node.m_apply_parameter_batch(params).m_is_ok(), node_id
        pipe = AudioPipelineService(
            graph_service=graph,
            sample_rate=IntegrationConstants.RATE,
            buffer_size=IntegrationConstants.BLOCK,
        )
        master = np.zeros_like(mic)
        for idx in range(0, mic.shape[0], IntegrationConstants.BLOCK):
            out = pipe.m_process_block(
                mic[idx : idx + IntegrationConstants.BLOCK].copy(),
                ref[idx : idx + IntegrationConstants.BLOCK].copy(),
                True,
            )
            master[idx : idx + IntegrationConstants.BLOCK] = out.m_get_master_buffer()
        return (master, graph)
    except Exception:
        raise
    finally:
        pass
