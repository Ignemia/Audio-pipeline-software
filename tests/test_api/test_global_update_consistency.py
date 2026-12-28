"""PUT /api/global is apply-then-commit: a failed live-node apply never reaches the document."""

from pathlib import Path

from src.audio import CommandExecutorConstants
from src.config import SettingsJsonKeys
from src.dsp_core import NodeConfigMode
from tests.support.failing_command_executor import FailingCommandExecutor
from tests.support.global_consistency_constants import GlobalConsistencyConstants
from tests.support.global_consistency_harness import GlobalConsistencyHarness


class TestGlobalUpdateConsistency:
    """Executor failure must leave document, live nodes, and engine config unchanged."""

    def test_executor_failure_leaves_persisted_mode_and_nodes_unchanged(
        self, tmp_path: Path
    ) -> None:
        """Verify timed-out executor reverts mode updates before committing settings store."""
        failing = FailingCommandExecutor()
        g = GlobalConsistencyHarness(tmp_path, failing)
        try:
            mode_before = g.m_persisted_mode()
            live_before = g.m_live_modes()
            revision_before = g.m_harness.m_state_store.m_get_sync_status().m_to_dict()

            res = g.m_put_global(
                {SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE}
            )

            assert res.m_is_err()
            assert res.m_get_message() == CommandExecutorConstants.MSG_TIMEOUT
            assert failing.m_calls == GlobalConsistencyConstants.EXPECTED_APPLY_CALLS
            assert g.m_persisted_mode() == mode_before
            assert g.m_live_modes() == live_before
            assert g.m_harness.m_state_store.m_get_sync_status().m_to_dict() == revision_before
        except Exception:
            raise
        finally:
            g.m_harness.m_shutdown()

    def test_executor_failure_leaves_persisted_device_name_unchanged(self, tmp_path: Path) -> None:
        """Verify timed-out executor preserves device selection when live apply fails."""
        g = GlobalConsistencyHarness(tmp_path, FailingCommandExecutor())
        try:
            name_before = g.m_persisted_device_name()
            params_before = g.m_live_input_device()

            res = g.m_put_global(
                {
                    SettingsJsonKeys.INPUT_DEVICE_NAME: (
                        GlobalConsistencyConstants.NEW_DEVICE_NAME
                    )
                }
            )

            assert res.m_is_err()
            assert g.m_persisted_device_name() == name_before
            assert g.m_live_input_device() == params_before
        except Exception:
            raise
        finally:
            g.m_harness.m_shutdown()

    def test_executor_failure_after_reconfigure_reverts_engine_config(
        self, tmp_path: Path
    ) -> None:
        """Verify buffer-size engine config rolls back cleanly on downstream node apply timeout."""
        g = GlobalConsistencyHarness(tmp_path, FailingCommandExecutor())
        try:
            buffer_before = g.m_harness.m_engine.m_get_config().m_get_buffer_size_preset()
            assert buffer_before != GlobalConsistencyConstants.NEW_BUFFER
            mode_before = g.m_persisted_mode()

            res = g.m_put_global(
                {
                    SettingsJsonKeys.BUFFER_SIZE: GlobalConsistencyConstants.NEW_BUFFER.value,
                    SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE,
                }
            )

            assert res.m_is_err()
            assert (
                g.m_harness.m_engine.m_get_config().m_get_buffer_size_preset() == buffer_before
            )
            assert g.m_persisted_mode() == mode_before
        except Exception:
            raise
        finally:
            g.m_harness.m_shutdown()

    def test_success_persists_and_applies_to_live_nodes(self, tmp_path: Path) -> None:
        """Verify successful PUT /api/global commits mode, device name, and live nodes."""
        g = GlobalConsistencyHarness(tmp_path, None)
        try:
            res = g.m_put_global(
                {
                    SettingsJsonKeys.APP_MODE: GlobalConsistencyConstants.NEW_MODE,
                    SettingsJsonKeys.INPUT_DEVICE_NAME: (
                        GlobalConsistencyConstants.NEW_DEVICE_NAME
                    ),
                }
            )

            assert res.m_is_ok()
            assert g.m_persisted_mode() == NodeConfigMode.ADVANCED
            assert g.m_persisted_device_name() == GlobalConsistencyConstants.NEW_DEVICE_NAME
            assert g.m_live_modes() == {NodeConfigMode.ADVANCED}
        except Exception:
            raise
        finally:
            g.m_harness.m_shutdown()

    def test_moved_index_opens_the_named_microphone(self, tmp_path: Path) -> None:
        """The page's index is from an older scan: the picked name decides, not that index."""
        g = GlobalConsistencyHarness(tmp_path, None)
        try:
            by_index = {
                dev.m_get_index(): dev.m_get_name()
                for dev in g.m_harness.m_discovery.m_get_input_devices()
            }
            for picked in by_index:
                for stale in by_index:
                    res = g.m_put_global(
                        {
                            SettingsJsonKeys.MIC_ALIAS: by_index[picked],
                            SettingsJsonKeys.INPUT_DEVICE_INDEX: stale,
                        }
                    )

                    assert res.m_is_ok(), res.m_get_message()
                    opened = g.m_harness.m_engine.m_get_config().m_get_input_device_index()
                    assert opened is not None
                    assert by_index[opened] == by_index[picked]
                    assert g.m_persisted_device_name() == by_index[picked]
                    if by_index[stale] == by_index[picked]:
                        assert opened == stale
        except Exception:
            raise
        finally:
            g.m_harness.m_shutdown()
