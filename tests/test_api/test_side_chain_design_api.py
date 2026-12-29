"""The filters of a level detector are designed before the DSP thread takes the settings."""

from collections.abc import Callable
from unittest.mock import MagicMock

import pytest
from scipy import signal

from src.api import NodeController
from src.api.api_response_keys import ApiResponseKeys
from src.app import DefaultPipelineCatalog
from src.audio.i_node_command_executor import CommandResult
from src.config import NodeSettingsModel, RuntimeEnvironmentMode
from src.config.saved_node_settings_applier import SavedNodeSettingsApplier
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult
from src.dsp_math import BiquadDesigner
from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys

# Corners no other test designs, so that no kept filter helps.
CASES: tuple[tuple[str, dict[str, object]], ...] = (
    (
        NodeIds.GATE,
        {GateParamKeys.SIDECHAIN_HPF_HZ: 187.25, GateParamKeys.SIDECHAIN_LPF_HZ: 3187.25},
    ),
    (NodeIds.COMP, {CompressorParamKeys.SIDECHAIN_HPF_HZ: 93.25}),
)


class TestSideChainDesign:
    """On the DSP thread a design would take several times as long as the rest of the change."""

    @staticmethod
    def c_WithoutDesign(
        monkeypatch: pytest.MonkeyPatch, command: Callable[[], ServiceResult[CommandResult]]
    ) -> ServiceResult[CommandResult]:
        """Run command as the DSP thread, on which a design fails."""
        try:
            with monkeypatch.context() as patch:
                patch.setattr(signal, "butter", MagicMock(side_effect=RuntimeError("DSP thread")))
                return command()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("node_id", "params"), CASES)
    def test_a_moved_corner_is_designed_before_the_command(
        self, monkeypatch: pytest.MonkeyPatch, node_id: str, params: dict[str, object]
    ) -> None:
        """PUT /api/nodes/<id> takes the corner over without a design inside the command."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            policy = DefaultPipelineCatalog.s_BuildPolicy(RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            executor = MagicMock()
            executor.m_execute.side_effect = lambda command, *_rest: self.c_WithoutDesign(
                monkeypatch, command
            )
            controller = NodeController(graph, policy, executor, MagicMock())
            BiquadDesigner.c_DesignButter.cache_clear()
            answer = controller.m_update_node(
                {ApiResponseKeys.NODE_ID: node_id}, {"params": params}
            )
            assert answer.m_is_ok(), answer.m_get_message()
            assert executor.m_execute.called
            node = graph.m_get_node(node_id).m_get_data()
            assert node is not None
            assert params.items() <= node.m_get_all_parameters().items()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("node_id", "params"), CASES)
    def test_saved_corners_are_designed_before_the_command(
        self, monkeypatch: pytest.MonkeyPatch, node_id: str, params: dict[str, object]
    ) -> None:
        """A profile needs the filters of the defaults and of its own values; both are ready."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            applier = SavedNodeSettingsApplier(graph)
            saved = {
                node_id: NodeSettingsModel(
                    node_id, mode=NodeConfigMode.ADVANCED, params=dict(params)
                )
            }
            BiquadDesigner.c_DesignButter.cache_clear()
            applier.m_prepare(saved)
            applied = self.c_WithoutDesign(
                monkeypatch, lambda: applier.m_apply(saved, NodeConfigMode.ADVANCED)
            )
            rejected = applied.m_get_data()
            assert isinstance(rejected, list)
            assert [entry for entry in rejected if entry.startswith(node_id)] == []
            node = graph.m_get_node(node_id).m_get_data()
            assert node is not None
            assert params.items() <= node.m_get_all_parameters().items()
        except Exception:
            raise
        finally:
            pass
