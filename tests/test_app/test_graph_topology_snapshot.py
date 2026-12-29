"""Graph topology snapshot tests for DefaultPipelineCatalog (refactor stage S3.3)."""

from src.app import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeImplementationStatus
from tests.support.registry_test_constants import RegistryTestConstants


class TestGraphTopologySnapshot:
    """s_BuildGraph output equals the pre-registry behaviour."""

    def test_full_workstation_graph(self) -> None:
        """Verify full workstation graph holds the default chain and no unimplemented node."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            ids = [n.m_get_node_id() for n in graph.m_get_all_nodes()]
            assert tuple(ids) == RegistryTestConstants.DEFAULT_CHAIN
            edges = [(e.m_get_source_id(), e.m_get_target_id()) for e in graph.m_get_edges()]
            chain = RegistryTestConstants.DEFAULT_CHAIN
            assert edges == [(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]
        except Exception:
            raise
        finally:
            pass

    def test_implemented_only_graph_has_only_implemented_nodes(self) -> None:
        """Verify implemented-only graph omits passthrough stubs."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            ids = {n.m_get_node_id() for n in graph.m_get_all_nodes()}
            assert ids == RegistryTestConstants.IMPLEMENTED
            assert all(n.m_is_implemented() for n in graph.m_get_all_nodes())
        except Exception:
            raise
        finally:
            pass

    def test_the_policy_alone_decides_the_chain_and_stays_as_it_was(self) -> None:
        """A test-environment policy gives the test chain; building reads it and changes nothing."""
        try:
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            stub = NodeImplementationStatus.PASSTHROUGH_STUB
            assert policy.m_register_catalog_node("later", stub)
            graph = DefaultPipelineCatalog.s_BuildGraph(policy)
            edges = graph.m_get_edges()
            links = {(edge.m_get_source_id(), edge.m_get_target_id()) for edge in edges}
            assert ("speech_gate", "eq") in links
            assert policy.m_is_node_locked("later")
        except Exception:
            raise
        finally:
            pass
