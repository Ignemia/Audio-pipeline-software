"""ApiHarness paired with a custom GlobalSettingsController executor."""

from pathlib import Path

from src.api import GlobalSettingsController, SpeakerCaptureSwitch
from src.audio import INodeCommandExecutor
from src.config import GlobalSettingsApplyService
from src.dsp_core import NodeConfigMode, ServiceResult
from src.dsp_graph import GraphConstants
from tests.support.api_harness import ApiHarness


class GlobalConsistencyHarness:
    """ApiHarness plus a second GlobalSettingsController wired to a custom executor."""

    def __init__(self, tmp_path: Path, executor: INodeCommandExecutor | None) -> None:
        """Boot ApiHarness and controller wired to ``executor``."""
        try:
            self.m_harness: ApiHarness = ApiHarness(
                tmp_path / "cfg", tmp_path / "rec"
            )
            self.m_apply: GlobalSettingsApplyService = GlobalSettingsApplyService(
                self.m_harness.m_engine,
                self.m_harness.m_discovery,
                self.m_harness.m_pipeline,
                self.m_harness.m_state_store,
                SpeakerCaptureSwitch(self.m_harness.m_engine, self.m_harness.m_pipeline).m_sync,
                command_executor=executor,
                write_lock=self.m_harness.m_write_lock,
            )
            self.m_controller: GlobalSettingsController = GlobalSettingsController(
                self.m_apply,
                self.m_harness.m_engine,
                self.m_harness.m_state_store,
                write_lock=self.m_harness.m_write_lock,
            )
        except Exception:
            raise
        finally:
            pass

    def m_put_global(self, payload: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Invoke GlobalSettingsController.m_update_global directly."""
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
