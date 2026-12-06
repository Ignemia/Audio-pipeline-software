"""PUT /api/global is apply-then-commit: a failed live-node apply never reaches the document."""

from collections.abc import Callable
from pathlib import Path

from src.api.controllers import EngineControlController
from src.audio.command_executor import INodeCommandExecutor, T
from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.engine import BufferSizePreset
from src.config import SettingsJsonKeys
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import GraphConstants
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class GlobalConsistencyConstants:
    """Payload values and counters used by the global-update consistency tests."""

    NEW_MODE: str = "adv"
    NEW_DEVICE_NAME: str = "Consistency Test Mic"
    NEW_BUFFER: BufferSizePreset = BufferSizePreset.STABLE
    EXPECTED_APPLY_CALLS: int = 1


class FailingCommandExecutor(INodeCommandExecutor):
    """Stand-in for a DSP worker that is too busy: never runs the command, reports a timeout."""

    def __init__(self) -> None:
        self.calls: int = 0

    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        _ = (command, timeout_s)
        self.calls += 1
        return ServiceResult.s_Err(CommandExecutorConstants.MSG_TIMEOUT, code=StatusCode.ERROR)


class GlobalConsistencyHarness:
    """M11 harness plus a second EngineControlController wired to a custom executor."""

    def __init__(self, tmp_path: Path, executor: INodeCommandExecutor | None) -> None:
        self.h: M11GateApiHarness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        self.controller: EngineControlController = EngineControlController(
            self.h.engine,
            self.h.discovery,
            self.h.pipeline,
            self.h.recorder,
            self.h.browser_stream,
            state_store=self.h.state_store,
            env_policy=self.h.env_policy,
            command_executor=executor,
        )

    def put_global(self, payload: dict[str, object]) -> ServiceResult[dict[str, object]]:
        return self.controller.update_global({}, payload)

    def persisted_mode(self) -> NodeConfigMode:
        return (
            self.h.state_store.m_get_document_snapshot()
            .m_get_global_settings()
            .m_get_app_mode()
        )

    def persisted_device_name(self) -> str:
        return (
            self.h.state_store.m_get_document_snapshot()
            .m_get_global_settings()
            .m_get_input_device_name()
        )

    def live_modes(self) -> set[NodeConfigMode]:
        return {node.m_get_config_mode() for node in self.h.graph.m_get_all_nodes()}

    def live_input_device(self) -> dict[str, object]:
        node = self.h.graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
        assert node is not None
        return node.m_get_all_parameters()


class TestGlobalUpdateConsistency:
    """Executor failure must leave document, live nodes, and engine config unchanged."""

    def test_executor_failure_leaves_persisted_mode_and_nodes_unchanged(
        self, tmp_path: Path
    ) -> None:
        failing = FailingCommandExecutor()
        g = GlobalConsistencyHarness(tmp_path, failing)
        try:
            mode_before = g.persisted_mode()
            live_before = g.live_modes()
            revision_before = g.h.state_store.m_get_sync_status().m_to_dict()

            res = g.put_global({SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE})

            assert res.m_is_err()
            assert res.m_get_message() == CommandExecutorConstants.MSG_TIMEOUT
            assert failing.calls == GlobalConsistencyConstants.EXPECTED_APPLY_CALLS
            assert g.persisted_mode() == mode_before
            assert g.live_modes() == live_before
            assert g.h.state_store.m_get_sync_status().m_to_dict() == revision_before
        finally:
            g.h.shutdown()

    def test_executor_failure_leaves_persisted_device_name_unchanged(self, tmp_path: Path) -> None:
        g = GlobalConsistencyHarness(tmp_path, FailingCommandExecutor())
        try:
            name_before = g.persisted_device_name()
            params_before = g.live_input_device()

            res = g.put_global(
                {SettingsJsonKeys.INPUT_DEVICE_NAME: GlobalConsistencyConstants.NEW_DEVICE_NAME}
            )

            assert res.m_is_err()
            assert g.persisted_device_name() == name_before
            assert g.live_input_device() == params_before
        finally:
            g.h.shutdown()

    def test_executor_failure_after_reconfigure_reverts_engine_config(
        self, tmp_path: Path
    ) -> None:
        g = GlobalConsistencyHarness(tmp_path, FailingCommandExecutor())
        try:
            buffer_before = g.h.engine.get_config().get_buffer_size_preset()
            assert buffer_before != GlobalConsistencyConstants.NEW_BUFFER
            mode_before = g.persisted_mode()

            res = g.put_global(
                {
                    SettingsJsonKeys.BUFFER_SIZE: GlobalConsistencyConstants.NEW_BUFFER.value,
                    SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE,
                }
            )

            assert res.m_is_err()
            assert g.h.engine.get_config().get_buffer_size_preset() == buffer_before
            assert g.persisted_mode() == mode_before
        finally:
            g.h.shutdown()

    def test_success_persists_and_applies_to_live_nodes(self, tmp_path: Path) -> None:
        g = GlobalConsistencyHarness(tmp_path, None)
        try:
            res = g.put_global(
                {
                    SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE,
                    SettingsJsonKeys.INPUT_DEVICE_NAME: GlobalConsistencyConstants.NEW_DEVICE_NAME,
                }
            )

            assert res.m_is_ok()
            assert g.persisted_mode() == NodeConfigMode.ADVANCED
            assert g.persisted_device_name() == GlobalConsistencyConstants.NEW_DEVICE_NAME
            assert g.live_modes() == {NodeConfigMode.ADVANCED}
        finally:
            g.h.shutdown()
