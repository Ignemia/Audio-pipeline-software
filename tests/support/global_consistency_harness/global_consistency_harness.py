"""M11 harness paired with a custom EngineControlController executor."""

from pathlib import Path

from src.api import EngineControlController
from src.audio import INodeCommandExecutor
from src.dsp_core import NodeConfigMode, ServiceResult
from src.dsp_graph import GraphConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness


class GlobalConsistencyHarness:
    """M11 harness plus a second EngineControlController wired to a custom executor."""

    def __init__(self, tmp_path: Path, executor: INodeCommandExecutor | None) -> None:
        """Boot M11GateApiHarness and controller wired to ``executor``."""
        try:
            self.m_harness: M11GateApiHarness = M11GateApiHarness(
                tmp_path / "cfg", tmp_path / "rec"
            )
            self.m_controller: EngineControlController = EngineControlController(
                self.m_harness.m_engine,
                self.m_harness.m_discovery,
                self.m_harness.m_pipeline,
                self.m_harness.m_recorder,
                self.m_harness.m_browser_stream,
                state_store=self.m_harness.m_state_store,
                env_policy=self.m_harness.m_env_policy,
                command_executor=executor,
            )
        except Exception:
            raise
        finally:
            pass

    def m_put_global(self, payload: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Invoke EngineControlController.m_update_global directly."""
        try:
            return self.m_controller.m_update_global({}, payload)
        except Exception:
            raise
        finally:
            pass

    def m_persisted_mode(self) -> NodeConfigMode:
        """Return persisted global app mode."""
        try:
            return (
                self.m_harness.m_state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_app_mode()
            )
        except Exception:
            raise
        finally:
            pass

    def m_persisted_device_name(self) -> str:
        """Return persisted input device name."""
        try:
            return (
                self.m_harness.m_state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_name()
            )
        except Exception:
            raise
        finally:
            pass

    def m_live_modes(self) -> set[NodeConfigMode]:
        """Return set of config modes across live DSP graph nodes."""
        try:
            return {node.m_get_config_mode() for node in self.m_harness.m_graph.m_get_all_nodes()}
        except Exception:
            raise
        finally:
            pass

    def m_live_input_device(self) -> dict[str, object]:
        """Return live parameters dict from input node."""
        try:
            node = self.m_harness.m_graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
            assert node is not None
            return node.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass
