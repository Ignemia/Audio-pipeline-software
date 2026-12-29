"""A file that names only a few settings changes those, and the report tells the truth."""

import pytest

from src.config import DefaultSettingsFactory, ImportAction, UserSettingsDocument
from src.dsp_core import NodeIds
from src.dsp_graph import GraphEdge
from src.dsp_nodes.denoise import DenoiseParamKeys
from tests.support.loader_probe import LoaderProbe


class TestImportPartialFiles:
    """What a partial file does to the settings the user already has."""

    @staticmethod
    def c_Settings(node_id: str, params: dict[str, object]) -> UserSettingsDocument:
        """Return the default settings with these values on one node."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[node_id] = nodes[node_id].m_with_updates(params=params)
            return document.m_with_updates(nodes=nodes)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("edges", [{}, {"edges": "none"}])
    def test_nodes_without_wiring_never_leave_a_hidden_node_in_the_chain(
        self, edges: dict[str, object]
    ) -> None:
        """Taking a node out of the chain needs new wires, so the canvas stays as it is."""
        try:
            chain = [NodeIds.INPUT, NodeIds.GATE, NodeIds.EQ, NodeIds.OUTPUT]
            current = DefaultSettingsFactory.s_CreateDefaultDocument().m_with_updates(
                active_nodes=chain, edges=GraphEdge.s_Chain(chain)
            )

            probe = LoaderProbe(
                current, {"graph": {"active_nodes": [NodeIds.INPUT, NodeIds.OUTPUT], **edges}}
            )

            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_active_nodes() == current.m_get_active_nodes()
            assert merged.m_get_edges() == current.m_get_edges()
            assert "graph.active_nodes" in probe.m_get_paths(ImportAction.REJECTED)
        except Exception:
            raise
        finally:
            pass

    def test_nodes_without_wiring_drop_the_wires_of_a_removed_side_branch(self) -> None:
        """The voice still reaches the output, so the new canvas is taken over."""
        try:
            chain = [NodeIds.INPUT, NodeIds.GATE, NodeIds.OUTPUT]
            wires = GraphEdge.s_Chain(chain)
            current = DefaultSettingsFactory.s_CreateDefaultDocument().m_with_updates(
                active_nodes=[*chain, NodeIds.EQ],
                edges=[*wires, GraphEdge(NodeIds.GATE, NodeIds.EQ)],
            )

            probe = LoaderProbe(current, {"graph": {"active_nodes": chain}})

            merged = probe.m_get_document()
            assert merged is not None
            assert set(merged.m_get_active_nodes()) == set(chain)
            assert list(merged.m_get_edges()) == wires
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("device", "expected", "action"),
        [
            ("my graphics card", "cpu", ImportAction.REJECTED),
            ("", "cpu", ImportAction.REJECTED),
            (" auto ", "auto", ImportAction.APPLIED),
        ],
    )
    def test_only_a_known_denoise_device_replaces_the_current_one(
        self, device: str, expected: str, action: ImportAction
    ) -> None:
        """The node refuses any other name, which would clear the choice of the user."""
        try:
            probe = LoaderProbe(
                self.c_Settings(NodeIds.DENOISE, {DenoiseParamKeys.DEVICE: "cpu"}),
                {"nodes": {"denoise": {"params": {"device": device}}}},
            )
            assert probe.m_get_params(NodeIds.DENOISE)[DenoiseParamKeys.DEVICE] == expected
            assert probe.m_get_count(action) == 1
        except Exception:
            raise
        finally:
            pass
