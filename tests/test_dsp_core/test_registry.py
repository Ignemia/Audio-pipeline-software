"""NodeRegistry registration, lookup, and error validation tests (refactor stage S3.3)."""

from typing import cast
from unittest.mock import Mock

import pytest

from src.dsp_core import (
    AudioNode,
    INodeFactory,
    NodeImplementationStatus,
    NodeMeta,
    NodeRegistry,
    NodeRegistryConstants,
    StatusCode,
)
from src.dsp_nodes.class_node_factory import ClassNodeFactory
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.registry_test_constants import RegistryTestConstants


class TestNodeRegistry:
    """Registry behaviour independent of any concrete node."""

    def test_register_create_and_metadata_round_trip(self) -> None:
        """Verify registering a node factory preserves metadata and instantiation."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_duplicate_and_unknown_ids_rejected(self) -> None:
        """Verify duplicate registrations and missing lookups return invalid status."""
        try:
            registry = NodeRegistry()
            meta = NodeMeta("probe", "Probe", NodeImplementationStatus.PASSTHROUGH_STUB)
            factory: INodeFactory = ClassNodeFactory(PassthroughAudioNode)
            assert registry.m_register(meta, factory).m_is_ok()
            dup = registry.m_register(meta, factory)
            assert dup.m_is_err() and dup.m_get_code() == StatusCode.INVALID_PARAMETER
            assert registry.m_create("missing", RegistryTestConstants.RATE).m_is_err()
            assert registry.m_get_meta("missing").m_is_err()
            assert not registry.m_has("missing")
        except Exception:
            raise
        finally:
            pass

    def test_list_meta_preserves_registration_order(self) -> None:
        """Verify m_list_meta preserves registration order."""
        try:
            registry = NodeRegistry()
            for node_id in ("b", "a", "c"):
                registry.m_register(
                    NodeMeta(node_id, node_id, NodeImplementationStatus.PASSTHROUGH_STUB),
                    ClassNodeFactory(PassthroughAudioNode),
                )
            assert [m.m_node_id for m in registry.m_list_meta()] == ["b", "a", "c"]
        except Exception:
            raise
        finally:
            pass

    def test_factory_without_meta_reports_the_cause(self) -> None:
        """A missing NodeMeta surfaces as the factory's own error, not an AttributeError."""
        try:
            with pytest.raises(RuntimeError, match="NodeMeta is required"):
                factory = ClassNodeFactory(PassthroughAudioNode)
                factory.m_create(cast(NodeMeta, None), RegistryTestConstants.RATE)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("failure", [ValueError("bad rate"), TypeError("bad argument")])
    def test_a_failing_factory_gives_an_error_result(self, failure: Exception) -> None:
        """A factory that refuses its arguments is reported, not raised."""
        try:
            registry = NodeRegistry()
            factory = Mock(spec=INodeFactory)
            factory.m_create.side_effect = failure
            meta = NodeMeta("probe", "Probe", NodeImplementationStatus.PASSTHROUGH_STUB)
            assert registry.m_register(meta, factory).m_is_ok()
            res = registry.m_create("probe", RegistryTestConstants.RATE)
            assert res.m_is_err() and res.m_get_code() == StatusCode.ERROR
            assert res.m_get_message() == f"{NodeRegistryConstants.MSG_CREATE_FAILED}: {failure}"
        except Exception:
            raise
        finally:
            pass
