"""Smoke tests for NodeRegistry, loopback resolver, and AudioPipelineService."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.audio import LoopbackTargetResolver
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeIds, NodeRegistry
from src.dsp_graph import AudioPipelineService, AuditionMode, AuditionSelection
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Run_Blocks
from tests.support.audition_switcher import AuditionSwitcher

pytestmark = pytest.mark.smoke


class TestSmokeCoreAndGraph:
    """Registry, resolver, and pipeline on real audio."""

    def test_registry_creates_and_runs_every_node(self) -> None:
        """Verify every registered node, as it is created, hands the voice on within bounds."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            clip = SmokeSignals.s_Vocal()[: SmokeConstants.RATE]
            for meta in registry.m_list_meta():
                node = registry.m_create(meta.m_node_id, SmokeConstants.RATE).m_get_data()
                out = Smoke_Run_Blocks(node, clip)
                assert out.shape == clip.shape and np.isfinite(out).all(), meta.m_node_id
                peak = float(np.max(np.abs(out)))
                in_bounds = SmokeConstants.AUDIBLE_PEAK <= peak <= SmokeConstants.PEAK_LIMIT
                assert in_bounds, f"{meta.m_node_id}: {peak}"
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
            assert graph.m_get_active_plan().m_ordered_ids == SmokeConstants.V4_CHAIN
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
                samples = master.m_master_buffer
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
        """Verify each audition selection is taken and that the monitor plays its nodes."""
        try:
            clip = SmokeSignals.s_Vocal()[: SmokeConstants.RATE]
            faded = int(SmokeConstants.RATE * AuditionConstants.CROSSFADE_MS / 1000.0)
            gate_chain = (NodeIds.INPUT, NodeIds.GATE)
            multi_ids = (NodeIds.GATE, NodeIds.OUTPUT)
            cases = (
                (AuditionSelection(), ()),
                (AuditionSelection.s_FromNodeIds((NodeIds.INPUT,)), (NodeIds.INPUT,)),
                (AuditionSelection.s_FromNodeIds((NodeIds.GATE,)), gate_chain),
                (
                    AuditionSelection.s_FromNodeIds(multi_ids, AuditionMode.MULTI_SUBCHAIN),
                    multi_ids,
                ),
            )
            for selection, heard_ids in cases:
                pipe = AudioPipelineService(
                    graph_service=DefaultPipelineCatalog.s_BuildGraph(),
                    sample_rate=SmokeConstants.RATE,
                    buffer_size=SmokeConstants.BLOCK,
                )
                assert AuditionSwitcher.s_Switch(pipe, selection).m_is_ok()
                monitor = np.zeros_like(clip)
                master = np.zeros_like(clip)
                for idx in range(0, clip.shape[0], SmokeConstants.BLOCK):
                    out = pipe.m_process_block(clip[idx : idx + SmokeConstants.BLOCK].copy())
                    assert tuple(n.m_get_node_id() for n in out.m_audition_nodes) == heard_ids
                    monitor[idx : idx + SmokeConstants.BLOCK] = out.m_monitor_buffer
                    master[idx : idx + SmokeConstants.BLOCK] = out.m_master_buffer
                for buffer in (monitor, master):
                    assert np.isfinite(buffer).all()
                    assert float(np.max(np.abs(buffer))) <= SmokeConstants.PEAK_LIMIT
                assert float(np.max(np.abs(monitor))) >= SmokeConstants.AUDIBLE_PEAK
                expected = master
                if heard_ids:
                    graph = DefaultPipelineCatalog.s_BuildGraph()
                    expected = clip
                    for node_id in heard_ids:
                        node = graph.m_get_node(node_id).m_get_data()
                        expected = Smoke_Run_Blocks(node, expected)
                np.testing.assert_allclose(monitor[faded:], expected[faded:], atol=1e-6)
        except Exception:
            raise
        finally:
            pass
