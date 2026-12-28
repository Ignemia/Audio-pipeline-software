"""WindowsComApartmentScope against a fake ole32 that counts the calls."""

import ctypes
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from src.win32 import ComGuardConstants, WindowsComApartmentScope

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
            flags = ComGuardConstants.COINIT_APARTMENTTHREADED
            with WindowsComApartmentScope(flags) as scope:
                assert scope.m_is_initialized() and not scope.m_did_change_mode()
                assert scope.m_get_last_hr() == hresult
            assert not scope.m_is_initialized() and not scope.m_uninitialize()
            assert calls == [("initialize", flags), "uninitialize"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("hresult", "changed_mode"),
        [(ComGuardConstants.RPC_E_CHANGED_MODE_HRESULT, True), (OTHER_ERROR, False)],
    )
    def test_a_refused_apartment_is_not_released(
        self, monkeypatch: pytest.MonkeyPatch, hresult: int, changed_mode: bool
    ) -> None:
        """Another concurrency model or an error leaves the thread's COM count alone."""
        try:
            calls = self.c_FakeOle32(monkeypatch, hresult)
            with WindowsComApartmentScope() as scope:
                assert not scope.m_is_initialized()
                assert scope.m_did_change_mode() is changed_mode
                assert scope.m_get_last_hr() == hresult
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
                assert not scope.m_initialize() and not scope.m_is_initialized()
            assert calls == []
        except Exception:
            raise
        finally:
            pass
