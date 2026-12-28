"""WindowsComApartmentScope against a fake ole32 that counts the calls."""

import ctypes
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_core import DspLog
from src.win32 import ComApartmentResult, ComGuardConstants, WindowsComApartmentScope
from tests.support.recording_dsp_log_sink import RecordingDspLogSink

# E_OUTOFMEMORY (0x8007000E) as the signed 32-bit HRESULT Windows returns.
OTHER_ERROR = -2147024882


class TestWindowsComApartmentScope:
    """COM is released exactly as often as this scope acquired it."""

    @staticmethod
    def c_FakeOle32(
        monkeypatch: pytest.MonkeyPatch, hresult: int, platform: str = "win32"
    ) -> list[Any]:
        """Replace ole32 and the platform; return the list the calls are recorded in."""
        try:
            calls: list[Any] = []

            def initialize(_reserved: None, flags: int) -> int:
                """Record CoInitializeEx and answer hresult."""
                calls.append(("initialize", flags))
                return hresult

            def uninitialize() -> int:
                """Record CoUninitialize."""
                calls.append("uninitialize")
                return 0

            ole32 = SimpleNamespace(CoInitializeEx=initialize, CoUninitialize=uninitialize)
            monkeypatch.setattr(ctypes, "windll", SimpleNamespace(ole32=ole32), raising=False)
            monkeypatch.setattr(sys, "platform", platform)
            return calls
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "hresult", [ComGuardConstants.S_OK_HRESULT, ComGuardConstants.S_FALSE_HRESULT]
    )
    def test_an_acquired_apartment_is_released_once(
        self, monkeypatch: pytest.MonkeyPatch, hresult: int
    ) -> None:
        """S_OK and S_FALSE both count: one CoUninitialize, also after a second release."""
        try:
            calls = self.c_FakeOle32(monkeypatch, hresult)
            with WindowsComApartmentScope() as scope:
                assert scope.m_is_initialized()
            assert not scope.m_is_initialized() and not scope.m_uninitialize()
            flags = ComGuardConstants.COINIT_MULTITHREADED
            assert calls == [("initialize", flags), "uninitialize"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("hresult", "answer", "warnings"),
        [
            (ComGuardConstants.S_OK_HRESULT, ComApartmentResult.OWNED, 0),
            (
                ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT,
                ComApartmentResult.ALREADY_OTHER_MODE,
                0,
            ),
            (OTHER_ERROR, ComApartmentResult.FAILED, 1),
        ],
    )
    def test_only_a_real_failure_is_logged(
        self,
        monkeypatch: pytest.MonkeyPatch,
        hresult: int,
        answer: ComApartmentResult,
        warnings: int,
    ) -> None:
        """The answer names the outcome; only a failed CoInitializeEx warns."""
        try:
            self.c_FakeOle32(monkeypatch, hresult)
            sink = RecordingDspLogSink()
            DspLog.s_InstallSink(sink)
            scope = WindowsComApartmentScope()
            assert scope.m_initialize() is answer
            assert len(sink.m_entries) == warnings
            scope.m_uninitialize()
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    @pytest.mark.parametrize(
        "hresult", [ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT, OTHER_ERROR]
    )
    def test_a_refused_apartment_is_not_released(
        self, monkeypatch: pytest.MonkeyPatch, hresult: int
    ) -> None:
        """Another concurrency model or an error leaves the thread's COM count alone."""
        try:
            calls = self.c_FakeOle32(monkeypatch, hresult)
            with WindowsComApartmentScope() as scope:
                assert not scope.m_is_initialized()
            assert calls == [("initialize", ComGuardConstants.COINIT_MULTITHREADED)]
        except Exception:
            raise
        finally:
            pass

    def test_the_changed_mode_code_is_the_one_windows_returns(self) -> None:
        """RPC_E_CHANGED_MODE is 0x80010106; ctypes hands it over as a signed 32-bit number."""
        try:
            assert ctypes.c_int32(0x80010106).value == ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT
        except Exception:
            raise
        finally:
            pass

    def test_other_systems_never_call_com(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Outside Windows the scope does nothing."""
        try:
            calls = self.c_FakeOle32(monkeypatch, ComGuardConstants.S_OK_HRESULT, "linux")
            with WindowsComApartmentScope() as scope:
                assert scope.m_initialize() is ComApartmentResult.NOT_WINDOWS
                assert not scope.m_is_initialized()
            assert calls == []
        except Exception:
            raise
        finally:
            pass
