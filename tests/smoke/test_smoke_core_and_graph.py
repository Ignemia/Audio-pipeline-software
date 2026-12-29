"""Smoke tests for NodeRegistry, loopback resolver, and AudioPipelineService."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.audio import LoopbackTargetResolver
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeIds, NodeRegistry
from src.dsp_graph import AudioPipelineService, AuditionMode, AuditionSelection
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Run_Blocks

pytestmark = pytest.mark.smoke


class TestSmokeCoreAndGraph:
    """Registry, resolver, and pipeline on real audio."""

    def test_registry_creates_and_runs_every_node(self) -> None:
        """Verify every registered node initializes and outputs bounded finite samples."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            clip = SmokeSignals.s_Vocal()[: SmokeConstants.RATE]
            for meta in registry.m_list_meta():
                node = registry.m_create(meta.m_node_id, SmokeConstants.RATE).m_get_data()
                out = Smoke_Run_Blocks(node, clip)
                assert out.shape == clip.shape and np.isfinite(out).all(), meta.m_node_id
        except Exception:
            raise
        finally:
            pass

    def test_implemented_only_v4_chain_runs_real_audio(self) -> None:
        """Verify the --test-env V4 chain (SmokeConstants.V4_CHAIN) stays bounded."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            assert graph.m_get_active_plan().m_get_ordered_ids() == SmokeConstants.V4_CHAIN
            for node_id in SmokeConstants.V4_CHAIN:
                node = graph.m_get_node(node_id).m_get_data()
                assert node is not None and node.m_is_implemented(), node_id
            pipe = AudioPipelineService(
                graph_service=graph,
                sample_rate=SmokeConstants.RATE,
                buffer_size=SmokeConstants.BLOCK,
            )
            clip = SmokeSignals.s_Vocal()[: SmokeConstants.RATE]
            for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                master = pipe.m_process_block(clip[idx : idx + SmokeConstants.BLOCK].copy())
                samples = master.m_get_master_buffer()
                assert np.isfinite(samples).all()
                assert float(np.max(np.abs(samples))) <= SmokeConstants.PEAK_LIMIT
        except Exception:
            raise
        finally:
            pass

    def test_loopback_resolver_on_real_node(self) -> None:
        """Verify LoopbackTargetResolver requests loopback when AEC echo cancel is enabled."""
        try:
            aec = EchoCancellationNode(sample_rate=SmokeConstants.RATE)
            aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, True)
            assert LoopbackTargetResolver.s_Resolve(aec, True).m_should_run is True
        except Exception:
            raise
        finally:
            pass

    def test_pipeline_all_audition_modes(self) -> None:
        """Verify master, solo, node, and multi-subchain audition modes produce finite audio."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            pipe = AudioPipelineService(
                graph_service=graph,
                sample_rate=SmokeConstants.RATE,
                buffer_size=SmokeConstants.BLOCK,
            )
            clip = SmokeSignals.s_Vocal()[: SmokeConstants.RATE]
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
                        and float(np.max(np.abs(out.m_get_master_buffer())))
                        <= SmokeConstants.PEAK_LIMIT
                    )
        except Exception:
            raise
        finally:
            pass
