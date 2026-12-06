"""GET /api/state reports a degraded DSP chain instead of silent RUNNING (M12 review #10)."""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from src.api.controllers import ApiResponseKeys
from src.dsp_core import NodeFaultConstants
from src.dsp_nodes.compressor import CompressorNode
from tests.test_api.test_live_node_updates_api import LiveAudioFeeder
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class DspHealthApiConstants:
    """Node id, wait timing, and the valid parameter used to re-arm the compressor."""

    NODE_ID: str = "comp"
    HTTP_OK: int = 200
    WAIT_S: float = 5.0
    POLL_S: float = 0.01
    PARAM_RATIO: float = 3.0
    ENGINE_RUNNING: str = "RUNNING"
    BOOM: str = "compressor cannot handle this input"
    KEY_STATUS: str = "engine_status"
    KEY_HEALTH: str = ApiResponseKeys.DSP_HEALTH
    HEALTH_DEGRADED: str = "degraded"
    HEALTH_BYPASSED: str = "bypassed_nodes"
    HEALTH_FAULTED: str = "faulted_nodes"
    FAULT_BYPASSED: str = NodeFaultConstants.KEY_BYPASSED


class CompressorFault:
    """Switchable failure injected into CompressorNode._process_core."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.broken: bool = True
        original = CompressorNode.m_process_core
        fault = self

        def wrapper(node: CompressorNode, audio_buffer: np.ndarray) -> np.ndarray:
            if fault.broken:
                raise ValueError(DspHealthApiConstants.BOOM)
            return original(node, audio_buffer)

        monkeypatch.setattr(CompressorNode, "m_process_core", wrapper)


class TestDspHealthApi:
    """The HTTP state exposes degraded status, faulted nodes, and keeps legacy keys."""

    @staticmethod
    def _state(h: M11GateApiHarness) -> dict:
        code, resp = h.request_json("GET", "/api/state")
        assert code == DspHealthApiConstants.HTTP_OK
        return resp["data"]

    @staticmethod
    def _wait(h: M11GateApiHarness, predicate: Callable[[dict], bool]) -> bool:
        deadline = time.monotonic() + DspHealthApiConstants.WAIT_S
        while time.monotonic() < deadline:
            if predicate(TestDspHealthApi._state(h)):
                return True
            time.sleep(DspHealthApiConstants.POLL_S)
        return False

    def test_healthy_state_is_not_degraded_and_keeps_legacy_error_keys(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            data = self._state(h)
            assert data[ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 0,
                ApiResponseKeys.LAST_ERROR: "",
            }
            health = data[DspHealthApiConstants.KEY_HEALTH]
            assert health[DspHealthApiConstants.HEALTH_DEGRADED] is False
            assert health[DspHealthApiConstants.HEALTH_BYPASSED] == []
            assert health[DspHealthApiConstants.HEALTH_FAULTED] == []
        finally:
            h.shutdown()

    def test_failing_compressor_is_reported_bypassed_and_recovers_on_param_update(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fault = CompressorFault(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.engine.m_start().m_is_ok()
            feeder.start()
            assert self._wait(
                h,
                lambda d: DspHealthApiConstants.NODE_ID
                in d[DspHealthApiConstants.KEY_HEALTH][DspHealthApiConstants.HEALTH_BYPASSED],
            )
            data = self._state(h)
            assert data[DspHealthApiConstants.KEY_STATUS] == DspHealthApiConstants.ENGINE_RUNNING
            assert data[ApiResponseKeys.DSP_ERRORS][ApiResponseKeys.COUNT] >= 1
            assert DspHealthApiConstants.BOOM in data[ApiResponseKeys.DSP_ERRORS][
                ApiResponseKeys.LAST_ERROR
            ]
            health = data[DspHealthApiConstants.KEY_HEALTH]
            assert health[DspHealthApiConstants.HEALTH_DEGRADED] is True
            faulted = {n[NodeFaultConstants.KEY_NODE_ID]: n for n in health["faulted_nodes"]}
            assert faulted[DspHealthApiConstants.NODE_ID][DspHealthApiConstants.FAULT_BYPASSED]

            blocks = h.engine.m_get_blocks_processed()
            assert self._wait(h, lambda _d: h.engine.m_get_blocks_processed() > blocks)

            fault.broken = False
            code, _ = h.request_json(
                "PUT",
                f"/api/nodes/{DspHealthApiConstants.NODE_ID}",
                {"params": {"ratio": DspHealthApiConstants.PARAM_RATIO}},
            )
            assert code == DspHealthApiConstants.HTTP_OK
            assert self._wait(
                h,
                lambda d: d[DspHealthApiConstants.KEY_HEALTH][
                    DspHealthApiConstants.HEALTH_DEGRADED
                ]
                is False,
            )
        finally:
            feeder.stop()
            h.shutdown()
