"""GET /api/state reports a degraded DSP chain instead of silent RUNNING (M12 review #10)."""

import time
from collections.abc import Callable
from http import HTTPStatus
from pathlib import Path
from typing import Any

import pytest

from src.api import ApiResponseKeys
from src.dsp_core import NodeFaultConstants
from tests.support.compressor_fault import CompressorFault
from tests.support.dsp_health_api_constants import DspHealthApiConstants
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TestDspHealthApi:
    """The HTTP state exposes degraded status, faulted nodes, and keeps legacy keys."""

    @staticmethod
    def s_State(h: M11GateApiHarness) -> dict[str, Any]:
        """Fetch /api/state JSON data dictionary and assert HTTP 200."""
        try:
            code, resp = h.m_request_json("GET", "/api/state")
            assert code == HTTPStatus.OK
            return resp["data"]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Wait(h: M11GateApiHarness, predicate: Callable[[dict[str, Any]], bool]) -> bool:
        """Poll /api/state until ``predicate`` succeeds or WAIT_S expires."""
        try:
            deadline = time.monotonic() + DspHealthApiConstants.WAIT_S
            while time.monotonic() < deadline:
                if predicate(TestDspHealthApi.s_State(h)):
                    return True
                time.sleep(DspHealthApiConstants.POLL_S)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_healthy_state_is_not_degraded_and_keeps_legacy_error_keys(
        self, tmp_path: Path
    ) -> None:
        """Verify healthy engine reports non-degraded health and empty fault lists."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            data = self.s_State(h)
            assert data[ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 0,
                ApiResponseKeys.LAST_ERROR: "",
            }
            health = data[DspHealthApiConstants.KEY_HEALTH]
            assert health[DspHealthApiConstants.HEALTH_DEGRADED] is False
            assert health[DspHealthApiConstants.HEALTH_BYPASSED] == []
            assert health[DspHealthApiConstants.HEALTH_FAULTED] == []
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_failing_compressor_is_reported_bypassed_and_recovers_on_param_update(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify tripped compressor reports degraded bypass and recovers on param edit."""
        fault = CompressorFault(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            assert self.s_Wait(
                h,
                lambda d: (
                    DspHealthApiConstants.NODE_ID
                    in d[DspHealthApiConstants.KEY_HEALTH][DspHealthApiConstants.HEALTH_BYPASSED]
                ),
            )
            data = self.s_State(h)
            assert data[DspHealthApiConstants.KEY_STATUS] == DspHealthApiConstants.ENGINE_RUNNING
            assert data[ApiResponseKeys.DSP_ERRORS][ApiResponseKeys.COUNT] >= 1
            assert (
                DspHealthApiConstants.BOOM
                in (data[ApiResponseKeys.DSP_ERRORS][ApiResponseKeys.LAST_ERROR])
            )
            health = data[DspHealthApiConstants.KEY_HEALTH]
            assert health[DspHealthApiConstants.HEALTH_DEGRADED] is True
            faulted = {n[NodeFaultConstants.KEY_NODE_ID]: n for n in health["faulted_nodes"]}
            assert faulted[DspHealthApiConstants.NODE_ID][DspHealthApiConstants.FAULT_BYPASSED]

            blocks = h.m_engine.m_get_blocks_processed()
            assert self.s_Wait(h, lambda _d: h.m_engine.m_get_blocks_processed() > blocks)

            fault.m_broken = False
            code, _ = h.m_request_json(
                "PUT",
                f"/api/nodes/{DspHealthApiConstants.NODE_ID}",
                {"params": {"ratio": DspHealthApiConstants.PARAM_RATIO}},
            )
            assert code == HTTPStatus.OK
            assert self.s_Wait(
                h,
                lambda d: (
                    d[DspHealthApiConstants.KEY_HEALTH][DspHealthApiConstants.HEALTH_DEGRADED]
                    is False
                ),
            )
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()
