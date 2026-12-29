"""A profile, an import or a reset changes only the nodes whose settings differ."""

from unittest.mock import MagicMock

import pytest

from src.app.default_pipeline_catalog import DefaultPipelineCatalog
from src.config import DefaultSettingsFactory, NodeSettingsModel
from src.config.saved_node_settings_applier import SavedNodeSettingsApplier
from src.dsp_core import NodeConfigMode, NodeFaultState, NodeIds
from src.dsp_graph import AudioGraphService
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys
from tests.support.reset_counter import ResetCounter


class TestHydrationKeepsRunning:
    """What a node has learned and holds in its delay lines survives a change during a call."""

    @staticmethod
    def c_Apply(graph: AudioGraphService, nodes: dict[str, NodeSettingsModel]) -> bool:
        """Give the nodes these settings; every one must be taken."""
        try:
            applied = SavedNodeSettingsApplier(graph).m_apply(nodes, NodeConfigMode.BASIC)
            assert applied.m_is_ok() and applied.m_get_data() == []
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CountResets(graph: AudioGraphService) -> ResetCounter:
        """Note from now on which nodes are cleared or reset."""
        try:
            counter = ResetCounter()
            for node in graph.m_get_all_nodes():
                for method in ("m_reset", "m_clear_parameters"):
                    counter.m_wrap(node, node.m_get_node_id(), method)
            return counter
        except Exception:
            raise
        finally:
            pass

    def test_a_changed_value_resets_nothing(self) -> None:
        """Only the gate gets a new value; the echo canceller does not even count a change."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            nodes = DefaultSettingsFactory.s_CreateDefaultNodes()
            self.c_Apply(graph, nodes)
            counter = self.c_CountResets(graph)
            echo = graph.m_get_node(NodeIds.AEC).m_get_data()
            gate = graph.m_get_node(NodeIds.GATE).m_get_data()
            assert echo is not None and gate is not None
            version = echo.m_get_param_version()
            changed = nodes[NodeIds.GATE].m_with_updates(
                enabled=False, params={GateParamKeys.THRESH: -31.0}
            )

            self.c_Apply(graph, {**nodes, NodeIds.GATE: changed})

            assert counter.m_calls == []
            assert echo.m_get_param_version() == version
            assert not gate.m_is_enabled()
            assert gate.m_get_all_parameters() == changed.m_get_params()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", ["fast", "smooth"])
    def test_a_running_limiter_takes_the_saved_times_of_any_mode(self, mode: str) -> None:
        """The times are those of the document, not those that belong to its mode."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            nodes = DefaultSettingsFactory.s_CreateDefaultNodes()
            other = "smooth" if mode == "fast" else "fast"
            limiter = graph.m_get_node(NodeIds.LIMITER).m_get_data()
            assert limiter is not None
            assert limiter.m_set_parameter(LimiterParamKeys.REACTION_MODE, other).m_is_ok()
            wanted = nodes[NodeIds.LIMITER].m_with_updates(
                params={
                    LimiterParamKeys.REACTION_MODE: mode,
                    LimiterParamKeys.RELEASE: LimiterConstants.SMOOTH_RELEASE_MS,
                    LimiterParamKeys.LOOKAHEAD: LimiterConstants.FAST_LOOKAHEAD_MS,
                }
            )
            self.c_Apply(graph, {**nodes, NodeIds.LIMITER: wanted})
            assert limiter.m_get_all_parameters() == wanted.m_get_params()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("reason", ["faulted", "value missing", "not saved"])
    def test_a_node_that_needs_its_defaults_is_reset(
        self, monkeypatch: pytest.MonkeyPatch, reason: str
    ) -> None:
        """A node left out after faults comes back; a value nobody saved is the default one."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            nodes = DefaultSettingsFactory.s_CreateDefaultNodes()
            self.c_Apply(graph, nodes)
            gate = graph.m_get_node(NodeIds.GATE).m_get_data()
            assert gate is not None
            fresh = gate.m_get_all_parameters()[GateParamKeys.ATTACK]
            if reason == "faulted":
                tripped = MagicMock(spec=NodeFaultState)
                tripped.m_is_tripped.return_value = True
                monkeypatch.setattr(gate, "m_get_fault_state", lambda: tripped)
            else:
                assert gate.m_set_parameter(GateParamKeys.ATTACK, 9.0).m_is_ok()
            if reason == "value missing":
                params = nodes[NodeIds.GATE].m_get_params()
                del params[GateParamKeys.ATTACK]
                nodes[NodeIds.GATE] = NodeSettingsModel(NodeIds.GATE, params=params)
            if reason == "not saved":
                del nodes[NodeIds.GATE]
            counter = self.c_CountResets(graph)

            self.c_Apply(graph, nodes)

            assert set(counter.m_calls) == {NodeIds.GATE}
            assert gate.m_get_all_parameters()[GateParamKeys.ATTACK] == fresh
        except Exception:
            raise
        finally:
            pass
