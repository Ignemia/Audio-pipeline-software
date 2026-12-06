"""Graph topology snapshot tests for DefaultPipelineCatalog (refactor stage S3.3)."""

from main import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode
from tests.support.registry_test_constants import RegistryTestConstants


class TestGraphTopologySnapshot:
    """s_BuildGraph output equals the pre-registry behaviour."""

    def test_full_workstation_graph(self) -> None:
        """Verify full workstation graph includes full default chain and optional ANC nodes."""
        try:
            graph = DefaultPipelineCatalog.s_BuildDefaultGraph()
            ids = [n.m_get_node_id() for n in graph.m_get_all_nodes()]
            assert tuple(ids) == (
                RegistryTestConstants.DEFAULT_CHAIN + RegistryTestConstants.OPTIONAL
            )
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
                env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY
            )
            ids = {n.m_get_node_id() for n in graph.m_get_all_nodes()}
            assert ids == RegistryTestConstants.IMPLEMENTED
            assert all(n.m_is_implemented() for n in graph.m_get_all_nodes())
        except Exception:
            raise
        finally:
            pass
