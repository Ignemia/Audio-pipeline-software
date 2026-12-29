"""Engine keeps audio flowing through a failing node and reports degraded health."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.audio import AudioEngineConstants
from src.dsp_core import NodeFaultConstants, ServiceResult
from src.dsp_graph import AudioPipelineService
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_fault_test_constants import EngineFaultTestConstants
from tests.support.engine_stack import EngineStack
from tests.support.monitor_spy import MonitorSpy


class TestEngineFaultContainment:
    """Fail-over output keeps monitor, recorder and telemetry fed; health reports the fault."""

    @pytest.mark.expects_node_faults
    def test_failing_node_degrades_but_audio_keeps_flowing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify tripped failing node degrades health without halting monitor blocks."""
        try:
            stack = EngineStack(tmp_path)
            stack.m_probe.m_fail_remaining = EngineFaultTestConstants.PERSISTENT
            spy = MonitorSpy(stack)
            monkeypatch.setattr(
                stack.m_browser, "m_push_monitor_block", spy.m_push
            )
            assert stack.m_engine.m_start().m_is_ok()
            assert stack.m_engine.m_set_monitoring_enabled(True).m_is_ok()
            try:
                for idx in range(EngineFaultTestConstants.BLOCKS):
                    stack.m_stream().m_inject_samples(stack.m_block(idx))
                assert stack.m_wait_until(
                    lambda: stack.m_engine.m_get_blocks_processed()
                    >= EngineFaultTestConstants.MIN_FLOW_BLOCKS
                )
                health = stack.m_engine.m_get_dsp_health()
                assert health[AudioEngineConstants.KEY_DEGRADED] is True
                assert health[AudioEngineConstants.KEY_BYPASSED_NODES] == [
                    EngineCommandTestConstants.PROBE_ID
                ]
                limit = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT
                assert stack.m_engine.m_get_dsp_error_count() == limit
                assert stack.m_engine.m_get_last_dsp_error().startswith(
                    EngineCommandTestConstants.ERROR_PREFIX
                )
                assert spy.m_count >= EngineFaultTestConstants.MIN_FLOW_BLOCKS
                assert stack.m_engine.m_is_running()
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_parameter_update_rearms_a_recovered_node(self, tmp_path: Path) -> None:
        """Verify parameter edit clears bypass state once node stops failing."""
        try:
            stack = EngineStack(tmp_path)
            stack.m_probe.m_fail_remaining = EngineFaultTestConstants.PERSISTENT
            assert stack.m_engine.m_start().m_is_ok()
            try:
                for idx in range(EngineFaultTestConstants.BLOCKS):
                    stack.m_stream().m_inject_samples(stack.m_block(idx))
                assert stack.m_wait_until(
                    lambda: stack.m_engine.m_get_dsp_health()[
                        AudioEngineConstants.KEY_BYPASSED_NODES
                    ]
                    == [EngineCommandTestConstants.PROBE_ID]
                )
                stack.m_probe.m_fail_remaining = 0
                res = stack.m_engine.m_get_command_executor().m_execute(
                    lambda: ServiceResult.s_Ok(
                        stack.m_probe.m_set_parameter(
                            EngineFaultTestConstants.PARAM_KEY,
                            EngineFaultTestConstants.PARAM_VALUE,
                        ).m_is_ok()
                    ),
                    EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                )
                assert res.m_is_ok()
                for idx in range(EngineFaultTestConstants.MORE_BLOCKS):
                    stack.m_stream().m_inject_samples(
                        stack.m_block(EngineFaultTestConstants.BLOCKS + idx)
                    )
                assert stack.m_wait_until(
                    lambda: stack.m_engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED]
                    is False
                )
                assert stack.m_engine.m_get_dsp_health()[
                    AudioEngineConstants.KEY_BYPASSED_NODES
                ] == []
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_uncontained_worker_exception_is_degraded_until_a_block_succeeds(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify worker exception marks health degraded until clean blocks restore OK status."""
        try:
            stack = EngineStack(tmp_path)
            assert stack.m_engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED] is False
            assert stack.m_engine.m_start().m_is_ok()
            try:
                with monkeypatch.context() as patch:
                    broken = MagicMock(side_effect=ValueError(EngineFaultTestConstants.BOOM))
                    patch.setattr(AudioPipelineService, "m_process_block", broken)
                    stack.m_stream().m_inject_samples(stack.m_block(0))
                    # The text is written after the counts, so they are complete here.
                    assert stack.m_wait_until(
                        lambda: stack.m_engine.m_get_last_dsp_error()
                        == f"ValueError: {EngineFaultTestConstants.BOOM}"
                    )
                health = stack.m_engine.m_get_dsp_health()
                assert health[AudioEngineConstants.KEY_DEGRADED] is True
                assert health[AudioEngineConstants.KEY_CONSECUTIVE] == 1

                for idx in range(EngineFaultTestConstants.MORE_BLOCKS):
                    stack.m_stream().m_inject_samples(stack.m_block(idx))
                assert stack.m_wait_until(
                    lambda: stack.m_engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED]
                    is False
                )
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
