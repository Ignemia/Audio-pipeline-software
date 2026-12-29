"""DefaultNodeCatalog registration matrix and implemented-status tests."""

from src.app import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeIds, NodeImplementationStatus, NodeRegistry
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from tests.support.registry_test_constants import RegistryTestConstants


class TestDefaultNodeCatalog:
    """Catalog equals the legacy hard-coded lists."""

    def test_entries_match_legacy_matrix_and_order(self) -> None:
        """Verify default catalog ordering, optionality, and implementation flags."""
        try:
            registry = NodeRegistry()
            res = DefaultNodeCatalog.s_RegisterAll(registry)
            assert (
                res.m_is_ok() and res.m_get_data() == RegistryTestConstants.EXPECTED_ENTRIES
            )
            metas = registry.m_list_meta()
            chain = [
                m.m_node_id
                for m in sorted(
                    (m for m in metas if m.m_default_order is not None),
                    key=lambda m: m.m_default_order if m.m_default_order is not None else 0,
                )
            ]
            assert tuple(chain) == RegistryTestConstants.DEFAULT_CHAIN
            assert (
                tuple(m.m_node_id for m in metas if m.m_optional)
                == RegistryTestConstants.OPTIONAL
            )
            implemented = {
                m.m_node_id
                for m in metas
                if m.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            }
            assert implemented == RegistryTestConstants.IMPLEMENTED
        except Exception:
            raise
        finally:
            pass

    def test_register_all_twice_reports_duplicate(self) -> None:
        """Verify double registration of DefaultNodeCatalog returns error."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_comp_and_limiter_resolve_to_real_nodes_and_are_unlocked(self) -> None:
        """Verify compressor and limiter are registered as IMPLEMENTED and unlocked."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            expected = (
                (NodeIds.COMP, CompressorNode, CompressorParamKeys),
                (NodeIds.LIMITER, PeakLimiterNode, LimiterParamKeys),
            )
            for node_id, node_class, param_keys in expected:
                meta = next((m for m in registry.m_list_meta() if m.m_node_id == node_id), None)
                assert meta is not None
                assert meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
                assert meta.m_param_keys is param_keys
                node = registry.m_create(node_id, RegistryTestConstants.RATE).m_get_data()
                assert isinstance(node, node_class) and node.m_is_implemented()

            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            for node_id in (NodeIds.COMP, NodeIds.LIMITER):
                node_res = graph.m_get_node(node_id)
                assert node_res.m_is_ok()
                assert policy.m_validate_node_id(node_id, graph).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_node_ids_cover_catalog(self) -> None:
        """Verify NodeIds constants match DefaultNodeCatalog entries 1:1."""
        try:
            ids = {v for k, v in vars(NodeIds).items() if not k.startswith("_")}
            assert ids == {m.m_meta.m_node_id for m in DefaultNodeCatalog.s_Entries()}
        except Exception:
            raise
        finally:
            pass
