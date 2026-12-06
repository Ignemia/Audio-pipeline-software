"""Node registry, default catalog, substitutability battery, and graph topology snapshot (refactor
stage S3.3).
"""

import numpy as np

from main import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import (
    AudioNode,
    INodeFactory,
    NodeIds,
    NodeImplementationStatus,
    NodeMeta,
    NodeRegistry,
    StatusCode,
)
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from src.dsp_nodes.passthrough import PassthroughAudioNode


class RegistryTestConstants:
    """Expected catalog facts and battery geometry."""

    RATE: int = 48000
    BLOCK: int = 128
    EXPECTED_ENTRIES: int = 11
    DEFAULT_CHAIN: tuple = (
        "input",
        "aec",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    OPTIONAL: tuple = ("anc_input", "anc_filter")
    IMPLEMENTED: frozenset = frozenset(
        {"input", "aec", "gate", "comp", "limiter", "output"}
    )
    LOW_RATE: int = 16000


class TestNodeRegistry:
    """Registry behaviour independent of any concrete node."""

    def test_register_create_and_metadata_round_trip(self) -> None:
        registry = NodeRegistry()
        meta = NodeMeta("probe", "Probe", NodeImplementationStatus.PASSTHROUGH_STUB, 0)
        assert registry.m_register(meta, ClassNodeFactory(PassthroughAudioNode)).m_is_ok()
        assert registry.m_has("probe")
        assert registry.m_get_meta("probe").m_get_data() is meta
        res = registry.m_create("probe", RegistryTestConstants.RATE)
        node = res.m_get_data()
        assert res.m_is_ok() and isinstance(node, AudioNode)
        assert node.m_get_node_id() == "probe" and node.m_get_name() == "Probe"
        assert node.m_get_sample_rate() == RegistryTestConstants.RATE

    def test_duplicate_and_unknown_ids_rejected(self) -> None:
        registry = NodeRegistry()
        meta = NodeMeta("probe", "Probe", NodeImplementationStatus.PASSTHROUGH_STUB)
        factory: INodeFactory = ClassNodeFactory(PassthroughAudioNode)
        assert registry.m_register(meta, factory).m_is_ok()
        dup = registry.m_register(meta, factory)
        assert dup.m_is_err() and dup.m_get_code() == StatusCode.INVALID_PARAMETER
        assert registry.m_create("missing", RegistryTestConstants.RATE).m_is_err()
        assert registry.m_get_meta("missing").m_is_err()
        assert not registry.m_has("missing")

    def test_list_meta_preserves_registration_order(self) -> None:
        registry = NodeRegistry()
        for node_id in ("b", "a", "c"):
            registry.m_register(
                NodeMeta(node_id, node_id, NodeImplementationStatus.PASSTHROUGH_STUB),
                ClassNodeFactory(PassthroughAudioNode),
            )
        assert [m.m_node_id for m in registry.m_list_meta()] == ["b", "a", "c"]


class TestDefaultNodeCatalog:
    """Catalog equals the legacy hard-coded lists."""

    def test_entries_match_legacy_matrix_and_order(self) -> None:
        registry = NodeRegistry()
        res = DefaultNodeCatalog.s_RegisterAll(registry)
        assert res.m_is_ok() and res.m_get_data() == RegistryTestConstants.EXPECTED_ENTRIES
        metas = registry.m_list_meta()
        chain = [
            m.m_node_id
            for m in sorted(
                (m for m in metas if m.m_default_order is not None),
                key=lambda m: m.m_default_order if m.m_default_order is not None else 0,
            )
        ]
        assert tuple(chain) == RegistryTestConstants.DEFAULT_CHAIN
        assert tuple(m.m_node_id for m in metas if m.m_optional) == RegistryTestConstants.OPTIONAL
        implemented = {
            m.m_node_id
            for m in metas
            if m.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
        }
        assert implemented == RegistryTestConstants.IMPLEMENTED

    def test_register_all_twice_reports_duplicate(self) -> None:
        registry = NodeRegistry()
        assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
        assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_err()

    def test_comp_and_limiter_resolve_to_real_nodes_and_are_unlocked(self) -> None:
        registry = DefaultPipelineCatalog.s_BuildRegistry()
        expected = (
            (NodeIds.COMP, CompressorNode, CompressorParamKeys),
            (NodeIds.LIMITER, PeakLimiterNode, LimiterParamKeys),
        )
        for node_id, node_class, param_keys in expected:
            meta = registry.m_get_meta(node_id).m_get_data()
            assert meta is not None
            assert meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            assert meta.m_param_keys is param_keys
            node = registry.m_create(node_id, RegistryTestConstants.RATE).m_get_data()
            assert isinstance(node, node_class) and node.m_is_implemented()

        graph = DefaultPipelineCatalog.s_BuildGraph(
            env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY
        )
        policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        for node_id in (NodeIds.COMP, NodeIds.LIMITER):
            node_res = graph.m_get_node(node_id)
            assert node_res.m_is_ok()
            assert policy.m_validate_node_id(node_id, graph).m_is_ok()

    def test_node_ids_cover_catalog(self) -> None:
        ids = {v for k, v in vars(NodeIds).items() if not k.startswith("_")}
        assert ids == {m.m_meta.m_node_id for m in DefaultNodeCatalog.s_Entries()}


class TestLiskovSubstitution:
    """Every registered node survives the same generic battery."""

    def test_every_node_runs_generic_battery(self) -> None:
        registry = DefaultPipelineCatalog.s_BuildRegistry()
        silence = np.zeros(RegistryTestConstants.BLOCK, dtype=np.float32)
        clipping = np.full(RegistryTestConstants.BLOCK, 1.0, dtype=np.float32)
        for meta in registry.m_list_meta():
            node = registry.m_create(meta.m_node_id, RegistryTestConstants.RATE).m_get_data()
            assert node is not None
            assert node.m_get_node_id() == meta.m_node_id
            assert node.m_get_implementation_status() == meta.m_implementation_status
            for buf in (silence, clipping):
                out = node.m_process(buf.copy())
                assert out.shape == buf.shape and np.isfinite(out).all(), meta.m_node_id
            assert node.m_set_sample_rate(RegistryTestConstants.LOW_RATE).m_is_ok()
            assert node.m_reset() is True
            clone = node.m_create_audition_clone()
            assert isinstance(clone, AudioNode) and clone.m_get_node_id() == meta.m_node_id
            assert clone.m_sync_from(node) is True
            assert isinstance(node.m_get_telemetry().m_to_dict(), dict)


class TestGraphTopologySnapshot:
    """build_graph output equals the pre-registry behaviour."""

    def test_full_workstation_graph(self) -> None:
        graph = DefaultPipelineCatalog.s_BuildDefaultGraph()
        ids = [n.m_get_node_id() for n in graph.m_get_all_nodes()]
        assert tuple(ids) == RegistryTestConstants.DEFAULT_CHAIN + RegistryTestConstants.OPTIONAL
        edges = [(e.m_get_source_id(), e.m_get_target_id()) for e in graph.m_get_edges()]
        chain = RegistryTestConstants.DEFAULT_CHAIN
        assert edges == [(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]

    def test_implemented_only_graph_has_only_implemented_nodes(self) -> None:
        graph = DefaultPipelineCatalog.s_BuildGraph(
            env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY
        )
        ids = {n.m_get_node_id() for n in graph.m_get_all_nodes()}
        assert ids == RegistryTestConstants.IMPLEMENTED
        assert all(n.m_is_implemented() for n in graph.m_get_all_nodes())
