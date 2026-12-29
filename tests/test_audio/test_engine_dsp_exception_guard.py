"""Engine DSP exception guard tests."""

from pathlib import Path

import pytest

from src.dsp_core import NodeFaultConstants
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_stack import EngineStack


class TestEngineDspExceptionGuard:
    """A node exception skips that block and is counted; it never ends audio."""

    @pytest.mark.expects_node_faults
    def test_failing_blocks_are_counted_and_audio_resumes(self, tmp_path: Path) -> None:
        """Verify transient DSP failures increment counters and keep worker alive."""
        try:
            stack = EngineStack(tmp_path)
            stack.m_probe.m_fail_remaining = EngineCommandTestConstants.FAILING_BLOCKS
            assert stack.m_engine.m_start().m_is_ok()
            try:
                for idx in range(EngineCommandTestConstants.INJECT_BLOCKS):
                    stack.m_stream().m_inject_samples(stack.m_block(idx))
                assert stack.m_wait_until(
                    lambda: stack.m_engine.m_get_dsp_error_count()
                    == EngineCommandTestConstants.FAILING_BLOCKS
                    and stack.m_probe.m_processed >= 5
                )
                worker = stack.m_engine.m_worker_thread
                assert worker is not None and worker.is_alive()
                assert (
                    stack.m_engine.m_get_dsp_error_count()
                    == EngineCommandTestConstants.FAILING_BLOCKS
                )
                last = stack.m_engine.m_get_last_dsp_error()
                assert last.startswith(EngineCommandTestConstants.ERROR_PREFIX)
                assert "\n" not in last
                assert len(last) <= NodeFaultConstants.MAX_ERROR_TEXT_CHARS

                before = stack.m_probe.m_processed
                stack.m_stream().m_inject_samples(
                    stack.m_block(EngineCommandTestConstants.INJECT_BLOCKS)
                )
                assert stack.m_wait_until(lambda: stack.m_probe.m_processed > before)
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_healthy_engine_reports_no_errors(self, tmp_path: Path) -> None:
        """Verify healthy processing blocks yield zero error count and empty error text."""
        try:
            stack = EngineStack(tmp_path)
            assert stack.m_engine.m_start().m_is_ok()
            try:
                for idx in range(EngineCommandTestConstants.INJECT_BLOCKS):
                    stack.m_stream().m_inject_samples(stack.m_block(idx))
                assert stack.m_wait_until(lambda: stack.m_probe.m_processed >= 5)
                assert stack.m_engine.m_get_dsp_error_count() == 0
                assert stack.m_engine.m_get_last_dsp_error() == ""
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
