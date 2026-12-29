"""Whole-document node hydration failures are surfaced, not buried (M12 review finding #7)."""

import threading
from http import HTTPStatus
from pathlib import Path

import pytest

from src.api import ApiResponseKeys
from src.audio import CommandExecutorConstants, WorkerCommandExecutor
from src.config import StateStoreConstants, StateStoreJsonKeys
from tests.support.failing_command_executor import FailingCommandExecutor
from tests.support.hydration_failure_test_constants import HydrationFailureTestConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.spy_node_command_executor import SpyNodeCommandExecutor


class TestSettingsHydrationFailure:
    """A node apply that times out must fail the settings request instead of returning 200."""

    @classmethod
    def c_CurrentSettings(cls, h: M11GateApiHarness) -> dict[str, object]:
        """Fetch current persisted settings payload via GET /api/settings."""
        try:
            code, resp = h.m_request_json("GET", "/api/settings")
            assert code == HTTPStatus.OK
            return resp["data"][ApiResponseKeys.SETTINGS]
        except Exception:
            raise
        finally:
            pass

    def test_node_apply_uses_a_dedicated_timeout_larger_than_the_default(self) -> None:
        """Verify hydration timeout constant exceeds standard command timeout multiple."""
        try:
            assert StateStoreConstants.NODE_APPLY_TIMEOUT_S >= (
                CommandExecutorConstants.DEFAULT_TIMEOUT_S
                * HydrationFailureTestConstants.MIN_HYDRATION_TIMEOUT_MULTIPLE
            )
        except Exception:
            raise
        finally:
            pass

    def test_healthy_hydration_is_ok_and_requests_the_hydration_timeout(
        self, tmp_path: Path
    ) -> None:
        """Verify healthy hydration succeeds and passes dedicated hydration timeout."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            spy = SpyNodeCommandExecutor(h.m_hydrator.m_executor)
            h.m_hydrator.m_executor = spy
            res = h.m_hydrator.m_hydrate_runtime(h.m_state_store.m_get_document_snapshot())
            data = res.m_get_data()
            assert res.m_is_ok()
            assert data is not None
            assert data[StateStoreJsonKeys.NODES_APPLIED] is True
            assert spy.m_timeouts
            assert set(spy.m_timeouts) == {StateStoreConstants.NODE_APPLY_TIMEOUT_S}
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_hydrate_runtime_reports_error_with_full_payload_when_executor_fails(
        self, tmp_path: Path
    ) -> None:
        """Verify failing command executor surfaces error and warnings inside hydration data."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            stub = FailingCommandExecutor(HydrationFailureTestConstants.STUB_FAILURE, False)
            h.m_hydrator.m_executor = stub
            res = h.m_hydrator.m_hydrate_runtime(h.m_state_store.m_get_document_snapshot())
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
            assert stub.m_timeouts[0] == StateStoreConstants.NODE_APPLY_TIMEOUT_S
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_blocked_worker_makes_hydrate_runtime_fail_instead_of_silently_succeeding(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify stalled DSP worker causes hydration failure with timeout warning."""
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
            executor.m_attach_worker(blocker)
            h.m_hydrator.m_executor = executor
            res = h.m_hydrator.m_hydrate_runtime(h.m_state_store.m_get_document_snapshot())
            data = res.m_get_data()
            assert res.m_is_err()
            assert data is not None
            assert data[StateStoreJsonKeys.NODES_APPLIED] is False
            warnings = data[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings, list)
            assert any(CommandExecutorConstants.MSG_TIMEOUT in str(w) for w in warnings)
        except Exception:
            raise
        finally:
            release.set()
            blocker.join(timeout=HydrationFailureTestConstants.BLOCKER_JOIN_S)
            h.m_shutdown()

    def test_put_settings_returns_500_with_payload_when_node_apply_fails(
        self, tmp_path: Path
    ) -> None:
        """Verify PUT /api/settings returns 500 when executor fails live apply."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = self.c_CurrentSettings(h)
            h.m_hydrator.m_executor = FailingCommandExecutor(
                HydrationFailureTestConstants.STUB_FAILURE, False
            )
            code, body = h.m_request_json("PUT", "/api/settings", {"settings": doc})
            assert code == HTTPStatus.INTERNAL_SERVER_ERROR
            assert body["success"] is False
            assert body["message"] == StateStoreConstants.MSG_RUNTIME_NOT_APPLIED
            assert (
                body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is False
            )
            assert ApiResponseKeys.SETTINGS in body["data"]
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_reset_settings_returns_500_when_node_apply_fails(self, tmp_path: Path) -> None:
        """Verify POST /api/settings/reset returns 500 when executor fails live apply."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            h.m_hydrator.m_executor = FailingCommandExecutor(
                HydrationFailureTestConstants.STUB_FAILURE, False
            )
            code, body = h.m_request_json("POST", "/api/settings/reset", {})
            assert code == HTTPStatus.INTERNAL_SERVER_ERROR
            assert body["success"] is False
            assert (
                body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is False
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_put_and_reset_settings_stay_200_on_the_healthy_path(self, tmp_path: Path) -> None:
        """Verify PUT and POST reset stay 200 OK when worker responds normally."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = self.c_CurrentSettings(h)
            code, body = h.m_request_json("PUT", "/api/settings", {"settings": doc})
            assert code == HTTPStatus.OK
            hydration = body["data"][ApiResponseKeys.HYDRATION]
            assert hydration[StateStoreJsonKeys.NODES_APPLIED] is True
            code, body = h.m_request_json("POST", "/api/settings/reset", {})
            assert code == HTTPStatus.OK
            assert body["data"][ApiResponseKeys.HYDRATION][StateStoreJsonKeys.NODES_APPLIED] is True
        except Exception:
            raise
        finally:
            h.m_shutdown()
