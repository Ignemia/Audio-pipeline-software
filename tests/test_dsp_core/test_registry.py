"""Node registry, default catalog, substitutability battery, and graph topology snapshot (refactor
stage S3.3).
"""

import numpy as np

from main import DefaultPipelineCatalog
from src.config.environment import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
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
        assert registry.register(meta, ClassNodeFactory(PassthroughAudioNode)).is_ok()
        assert registry.has("probe")
        assert registry.get_meta("probe").get_data() is meta
        res = registry.create("probe", RegistryTestConstants.RATE)
        node = res.get_data()
        assert res.is_ok() and isinstance(node, AudioNode)
        assert node.get_node_id() == "probe" and node.get_name() == "Probe"
        assert node.get_sample_rate() == RegistryTestConstants.RATE

    def test_duplicate_and_unknown_ids_rejected(self) -> None:
        registry = NodeRegistry()
        meta = NodeMeta("probe", "Probe", NodeImplementationStatus.PASSTHROUGH_STUB)
        factory: INodeFactory = ClassNodeFactory(PassthroughAudioNode)
        assert registry.register(meta, factory).is_ok()
        dup = registry.register(meta, factory)
        assert dup.is_err() and dup.get_code() == StatusCode.INVALID_PARAMETER
        assert registry.create("missing", RegistryTestConstants.RATE).is_err()
        assert registry.get_meta("missing").is_err()
        assert not registry.has("missing")

    def test_list_meta_preserves_registration_order(self) -> None:
        registry = NodeRegistry()
        for node_id in ("b", "a", "c"):
            registry.register(
                NodeMeta(node_id, node_id, NodeImplementationStatus.PASSTHROUGH_STUB),
                ClassNodeFactory(PassthroughAudioNode),
            )
        assert [m.node_id for m in registry.list_meta()] == ["b", "a", "c"]


class TestDefaultNodeCatalog:
    """Catalog equals the legacy hard-coded lists."""

    def test_entries_match_legacy_matrix_and_order(self) -> None:
        registry = NodeRegistry()
        res = DefaultNodeCatalog.register_all(registry)
        assert res.is_ok() and res.get_data() == RegistryTestConstants.EXPECTED_ENTRIES
        metas = registry.list_meta()
        chain = [
            m.node_id
            for m in sorted(
                (m for m in metas if m.default_order is not None), key=lambda m: m.default_order
            )
        ]
        assert tuple(chain) == RegistryTestConstants.DEFAULT_CHAIN
        assert tuple(m.node_id for m in metas if m.optional) == RegistryTestConstants.OPTIONAL
        implemented = {
            m.node_id
            for m in metas
            if m.implementation_status == NodeImplementationStatus.IMPLEMENTED
        }
        assert implemented == RegistryTestConstants.IMPLEMENTED

    def test_register_all_twice_reports_duplicate(self) -> None:
        registry = NodeRegistry()
        assert DefaultNodeCatalog.register_all(registry).is_ok()
        assert DefaultNodeCatalog.register_all(registry).is_err()

    def test_comp_and_limiter_resolve_to_real_nodes_and_are_unlocked(self) -> None:
        registry = DefaultPipelineCatalog.build_registry()
        expected = (
            (NodeIds.COMP, CompressorNode, CompressorParamKeys),
            (NodeIds.LIMITER, PeakLimiterNode, LimiterParamKeys),
        )
        for node_id, node_class, param_keys in expected:
            meta = registry.get_meta(node_id).get_data()
            assert meta is not None
            assert meta.implementation_status == NodeImplementationStatus.IMPLEMENTED
            assert meta.param_keys is param_keys
            node = registry.create(node_id, RegistryTestConstants.RATE).get_data()
            assert isinstance(node, node_class) and node.is_implemented()

        graph = DefaultPipelineCatalog.build_graph(env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        for node_id in (NodeIds.COMP, NodeIds.LIMITER):
            node_res = graph.get_node(node_id)
            assert node_res.is_ok()
            assert policy.validate_node_id(node_id, graph).is_ok()

    def test_node_ids_cover_catalog(self) -> None:
        ids = {v for k, v in vars(NodeIds).items() if not k.startswith("_")}
        assert ids == {m.meta.node_id for m in DefaultNodeCatalog.entries()}


class TestLiskovSubstitution:
    """Every registered node survives the same generic battery."""

    def test_every_node_runs_generic_battery(self) -> None:
        registry = DefaultPipelineCatalog.build_registry()
        silence = np.zeros(RegistryTestConstants.BLOCK, dtype=np.float32)
        clipping = np.full(RegistryTestConstants.BLOCK, 1.0, dtype=np.float32)
        for meta in registry.list_meta():
            node = registry.create(meta.node_id, RegistryTestConstants.RATE).get_data()
            assert node is not None
            assert node.get_node_id() == meta.node_id
            assert node.get_implementation_status() == meta.implementation_status
            for buf in (silence, clipping):
                out = node.process(buf.copy())
                assert out.shape == buf.shape and np.isfinite(out).all(), meta.node_id
            assert node.set_sample_rate(RegistryTestConstants.LOW_RATE).is_ok()
            assert node.reset() is True
            clone = node.create_audition_clone()
            assert isinstance(clone, AudioNode) and clone.get_node_id() == meta.node_id
            assert clone.sync_from(node) is True
            assert isinstance(node.get_telemetry().to_dict(), dict)


class TestGraphTopologySnapshot:
    """build_graph output equals the pre-registry behaviour."""

    def test_full_workstation_graph(self) -> None:
        graph = DefaultPipelineCatalog.build_default_graph()
        ids = [n.get_node_id() for n in graph.get_all_nodes()]
        assert tuple(ids) == RegistryTestConstants.DEFAULT_CHAIN + RegistryTestConstants.OPTIONAL
        edges = [(e.get_source_id(), e.get_target_id()) for e in graph.get_edges()]
        chain = RegistryTestConstants.DEFAULT_CHAIN
        assert edges == [(chain[i], chain[i + 1]) for i in range(len(chain) - 1)]

    def test_implemented_only_graph_has_only_implemented_nodes(self) -> None:
        graph = DefaultPipelineCatalog.build_graph(env_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
        ids = {n.get_node_id() for n in graph.get_all_nodes()}
        assert ids == RegistryTestConstants.IMPLEMENTED
        assert all(n.is_implemented() for n in graph.get_all_nodes())
