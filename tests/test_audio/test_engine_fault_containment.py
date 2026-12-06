"""Engine keeps audio flowing through a failing node and reports a degraded state (review #10)."""

from pathlib import Path

import numpy as np
import pytest

from src.audio import AudioEngineConstants
from src.dsp_core import NodeFaultConstants, ServiceResult
from tests.test_audio.test_engine_command_path import EngineCommandTestConstants, EngineStack


class EngineFaultTestConstants:
    """Block counts and parameter used to re-arm the probe."""

    PERSISTENT: int = 10**9
    BLOCKS: int = 40
    MIN_FLOW_BLOCKS: int = 30
    PARAM_KEY: str = "trim"
    PARAM_VALUE: float = 1.0
    MORE_BLOCKS: int = 10
    BOOM: str = "escaped"


class MonitorSpy:
    """Counts blocks pushed to the browser monitor."""

    def __init__(self, stack: EngineStack) -> None:
        self.count: int = 0
        self._orig = stack.engine.m_browser_stream.m_push_monitor_block

    def push(self, block: np.ndarray) -> int:
        self.count += 1
        return self._orig(block)


class TestEngineFaultContainment:
    """Fail-over output keeps monitor, recorder and telemetry fed; health reports the fault."""

    def test_failing_node_degrades_but_audio_keeps_flowing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stack = EngineStack(tmp_path)
        stack.probe.fail_remaining = EngineFaultTestConstants.PERSISTENT
        spy = MonitorSpy(stack)
        monkeypatch.setattr(stack.engine.m_browser_stream, "m_push_monitor_block", spy.push)
        assert stack.engine.m_start().m_is_ok()
        assert stack.engine.m_set_monitoring_enabled(True).m_is_ok()
        try:
            for idx in range(EngineFaultTestConstants.BLOCKS):
                stack.stream().inject_samples(stack.block(idx))
            assert stack.wait_until(
                lambda: stack.engine.m_get_blocks_processed()
                >= EngineFaultTestConstants.MIN_FLOW_BLOCKS
            )
            health = stack.engine.m_get_dsp_health()
            assert health[AudioEngineConstants.KEY_DEGRADED] is True
            assert health[AudioEngineConstants.KEY_BYPASSED_NODES] == [
                EngineCommandTestConstants.PROBE_ID
            ]
            limit = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT
            assert stack.engine.m_get_dsp_error_count() == limit
            assert stack.engine.m_get_last_dsp_error().startswith(
                EngineCommandTestConstants.ERROR_PREFIX
            )
            assert spy.count >= EngineFaultTestConstants.MIN_FLOW_BLOCKS
            assert stack.engine.m_is_running()
        finally:
            assert stack.engine.m_stop().m_is_ok()

    def test_parameter_update_rearms_a_recovered_node(self, tmp_path: Path) -> None:
        stack = EngineStack(tmp_path)
        stack.probe.fail_remaining = EngineFaultTestConstants.PERSISTENT
        assert stack.engine.m_start().m_is_ok()
        try:
            for idx in range(EngineFaultTestConstants.BLOCKS):
                stack.stream().inject_samples(stack.block(idx))
            assert stack.wait_until(
                lambda: stack.engine.m_get_dsp_health()[AudioEngineConstants.KEY_BYPASSED_NODES]
                == [EngineCommandTestConstants.PROBE_ID]
            )
            stack.probe.fail_remaining = 0
            res = stack.engine.m_get_command_executor().m_execute(
                lambda: ServiceResult.s_Ok(
                    stack.probe.m_set_parameter(
                        EngineFaultTestConstants.PARAM_KEY, EngineFaultTestConstants.PARAM_VALUE
                    ).m_is_ok()
                ),
                EngineCommandTestConstants.COMMAND_TIMEOUT_S,
            )
            assert res.m_is_ok()
            for idx in range(EngineFaultTestConstants.MORE_BLOCKS):
                stack.stream().inject_samples(stack.block(EngineFaultTestConstants.BLOCKS + idx))
            assert stack.wait_until(
                lambda: stack.engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED] is False
            )
            assert stack.engine.m_get_dsp_health()[AudioEngineConstants.KEY_BYPASSED_NODES] == []
        finally:
            assert stack.engine.m_stop().m_is_ok()

    def test_uncontained_worker_exception_is_degraded_until_a_block_succeeds(
        self, tmp_path: Path
    ) -> None:
        stack = EngineStack(tmp_path)
        assert stack.engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED] is False
        assert stack.engine.m_record_dsp_error(ValueError(EngineFaultTestConstants.BOOM))
        health = stack.engine.m_get_dsp_health()
        assert health[AudioEngineConstants.KEY_DEGRADED] is True
        assert health[AudioEngineConstants.KEY_CONSECUTIVE] == 1
        assert stack.engine.m_get_last_dsp_error() == f"ValueError: {EngineFaultTestConstants.BOOM}"

        assert stack.engine.m_start().m_is_ok()
        try:
            for idx in range(EngineFaultTestConstants.MORE_BLOCKS):
                stack.stream().inject_samples(stack.block(idx))
            assert stack.wait_until(
                lambda: stack.engine.m_get_dsp_health()[AudioEngineConstants.KEY_DEGRADED] is False
            )
        finally:
            assert stack.engine.m_stop().m_is_ok()
