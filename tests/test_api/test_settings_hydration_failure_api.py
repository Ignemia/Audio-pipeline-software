"""Whole-document node hydration failures are surfaced, not buried (M12 review finding #7)."""

import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from src.api.controllers import ApiResponseKeys
from src.audio.command_executor import INodeCommandExecutor, T
from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.config import StateStoreConstants, StateStoreJsonKeys
from src.dsp_core import ServiceResult, StatusCode
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class HydrationFailureTestConstants:
    """HTTP codes, timings, and stub messages used by the hydration failure tests."""

    HTTP_OK: int = 200
    HTTP_INTERNAL_ERROR: int = 500
    SHORT_TIMEOUT_S: float = 0.05
    STUB_FAILURE: str = "stub executor refused the command"
    BLOCKER_JOIN_S: float = 2.0
    MIN_HYDRATION_TIMEOUT_MULTIPLE: float = 4.0


class RecordingFailingExecutor(INodeCommandExecutor):
    """Executor stub that never runs the command and records every requested timeout."""

    def __init__(self) -> None:
        self.timeouts: list[float | None] = []

    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        _ = command
        self.timeouts.append(timeout_s)
        return ServiceResult.s_Err(
            HydrationFailureTestConstants.STUB_FAILURE, code=StatusCode.ERROR
        )


class TimeoutSpyExecutor(INodeCommandExecutor):
    """Delegates to a real executor while recording every requested timeout."""

    def __init__(self, inner: INodeCommandExecutor) -> None:
        self._inner: INodeCommandExecutor = inner
        self.timeouts: list[float | None] = []

    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        self.timeouts.append(timeout_s)
        return self._inner.execute(command, timeout_s)


class TestSettingsHydrationFailure:
    """A node apply that times out must fail the settings request instead of returning 200."""

    @classmethod
    def _current_settings(cls, h: M11GateApiHarness) -> dict[str, object]:
        code, resp = h.request_json("GET", "/api/settings")
        assert code == HydrationFailureTestConstants.HTTP_OK
        return resp["data"][ApiResponseKeys.SETTINGS]

    def test_node_apply_uses_a_dedicated_timeout_larger_than_the_default(self) -> None:
        assert StateStoreConstants.NODE_APPLY_TIMEOUT_S >= (
            CommandExecutorConstants.DEFAULT_TIMEOUT_S
            * HydrationFailureTestConstants.MIN_HYDRATION_TIMEOUT_MULTIPLE
        )

    def test_healthy_hydration_is_ok_and_requests_the_hydration_timeout(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            spy = TimeoutSpyExecutor(h.hydrator.m_executor)
            h.hydrator.m_executor = spy
            res = h.hydrator.m_hydrate_runtime(h.state_store.m_get_document_snapshot())
            data = res.m_get_data()
            assert res.m_is_ok()
            assert data is not None
            assert data[StateStoreJsonKeys.NODES_APPLIED] is True
            assert spy.timeouts
            assert set(spy.timeouts) == {StateStoreConstants.NODE_APPLY_TIMEOUT_S}
        finally:
            h.shutdown()

    def test_hydrate_runtime_reports_error_with_full_payload_when_executor_fails(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            stub = RecordingFailingExecutor()
            h.hydrator.m_executor = stub
            res = h.hydrator.m_hydrate_runtime(h.state_store.m_get_document_snapshot())
            data = res.m_get_data()
            assert res.m_is_err()
            assert res.m_get_message() == StateStoreConstants.MSG_RUNTIME_NOT_APPLIED
            assert data is not None
            assert data[StateStoreJsonKeys.NODES_APPLIED] is False
            assert StateStoreJsonKeys.RESOLVED_INPUT_INDEX in data
            warnings = data[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings, list)
            assert any(
                StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED in str(w)
                and HydrationFailureTestConstants.STUB_FAILURE in str(w)
                for w in warnings
            )
            assert stub.timeouts[0] == StateStoreConstants.NODE_APPLY_TIMEOUT_S
        finally:
            h.shutdown()

    def test_blocked_worker_makes_hydrate_runtime_fail_instead_of_silently_succeeding(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            StateStoreConstants,
            "NODE_APPLY_TIMEOUT_S",
            HydrationFailureTestConstants.SHORT_TIMEOUT_S,
        )
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        release = threading.Event()
        blocker = threading.Thread(target=release.wait, daemon=True)
        try:
            executor = WorkerCommandExecutor()
            blocker.start()
            executor.attach_worker(blocker)  # attached but never drains: a stalled DSP worker
            h.hydrator.m_executor = executor
            res = h.hydrator.m_hydrate_runtime(h.state_store.m_get_document_snapshot())
            data = res.m_get_data()
            assert res.m_is_err()
            assert data is not None
            assert data[StateStoreJsonKeys.NODES_APPLIED] is False
            warnings = data[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings, list)
            assert any(CommandExecutorConstants.MSG_TIMEOUT in str(w) for w in warnings)
        finally:
            release.set()
            blocker.join(timeout=HydrationFailureTestConstants.BLOCKER_JOIN_S)
            h.shutdown()

    def test_put_settings_returns_500_with_payload_when_node_apply_fails(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = self._current_settings(h)
            h.hydrator.m_executor = RecordingFailingExecutor()
            code, body = h.request_json("PUT", "/api/settings", {"settings": doc})
            assert code == HydrationFailureTestConstants.HTTP_INTERNAL_ERROR
            assert body["success"] is False
            assert body["message"] == StateStoreConstants.MSG_RUNTIME_NOT_APPLIED
            assert (
                body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is False
            )
            assert ApiResponseKeys.SETTINGS in body["data"]
        finally:
            h.shutdown()

    def test_reset_settings_returns_500_when_node_apply_fails(self, tmp_path: Path) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            h.hydrator.m_executor = RecordingFailingExecutor()
            code, body = h.request_json("POST", "/api/settings/reset", {})
            assert code == HydrationFailureTestConstants.HTTP_INTERNAL_ERROR
            assert body["success"] is False
            assert (
                body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is False
            )
        finally:
            h.shutdown()

    def test_put_and_reset_settings_stay_200_on_the_healthy_path(self, tmp_path: Path) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = self._current_settings(h)
            code, body = h.request_json("PUT", "/api/settings", {"settings": doc})
            assert code == HydrationFailureTestConstants.HTTP_OK
            hydration = body["data"][ApiResponseKeys.HYDRATION]
            assert hydration[StateStoreJsonKeys.NODES_APPLIED] is True
            code, body = h.request_json("POST", "/api/settings/reset", {})
            assert code == HydrationFailureTestConstants.HTTP_OK
            assert body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is True
        finally:
            h.shutdown()
