"""Regression tests ensuring WASAPI COM pointers are released before CoUninitialize."""

import contextlib
import ctypes
from collections.abc import Generator
from typing import Any

import pytest

from src.audio import (
    WasapiComVtableCaller,
    WasapiLoopbackEnumerator,
    WasapiLoopbackStream,
    WasapiSilentRenderKeeper,
)
from src.audio.wasapi_loopback_enumerator import wasapi_loopback_enumerator as enum_mod
from src.audio.wasapi_loopback_stream import wasapi_loopback_stream as stream_mod
from src.audio.wasapi_silent_render_keeper import wasapi_silent_render_keeper as keeper_mod
from src.dsp_core import ServiceResult
from src.win32 import ComGuardConstants


class TestWasapiComLifetime:
    """Verifies COM interfaces are released strictly inside WindowsComApartmentScope."""

    def test_loopback_stream_open_releases_com_before_scope_exit(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """m_open must release enum_ptr before WindowsComApartmentScope exits on failure."""
        try:
            events: list[str] = []
            fake_enum = ctypes.c_void_p(0x1001)

            @contextlib.contextmanager
            def _fake_scope() -> Generator[None, None, None]:
                """Record entry and exit around the fake COM apartment scope."""
                events.append("com_enter")
                try:
                    yield
                finally:
                    events.append("com_exit")

            def _fake_release(ptr: ctypes.c_void_p | None) -> bool:
                """Record pointer release events for lifetime ordering checks."""
                if ptr is not None and getattr(ptr, "value", None):
                    events.append(f"release:{ptr.value}")
                return True

            monkeypatch.setattr(stream_mod.sys, "platform", ComGuardConstants.PLATFORM_WIN32)
            monkeypatch.setattr(stream_mod, "WindowsComApartmentScope", _fake_scope)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                staticmethod(lambda: ServiceResult.s_Ok(fake_enum)),
            )
            monkeypatch.setattr(stream_mod, "Audio_Resolve_Device_Ptr", lambda _e, _id: None)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_ReleaseCom",
                staticmethod(_fake_release),
            )

            stream = WasapiLoopbackStream()
            res = stream.m_open()
            assert res.m_is_err()
            assert events == ["com_enter", f"release:{fake_enum.value}", "com_exit"]
        except Exception:
            raise
        finally:
            pass

    def test_loopback_enumerator_releases_com_before_scope_exit(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """m_enumerate_render_devices must release enum_ptr before COM scope exits."""
        try:
            events: list[str] = []
            fake_enum = ctypes.c_void_p(0x2002)

            @contextlib.contextmanager
            def _fake_scope() -> Generator[None, None, None]:
                """Record entry and exit around the fake COM apartment scope."""
                events.append("com_enter")
                try:
                    yield
                finally:
                    events.append("com_exit")

            def _fake_release(ptr: ctypes.c_void_p | None) -> bool:
                """Record pointer release events for lifetime ordering checks."""
                if ptr is not None and getattr(ptr, "value", None):
                    events.append(f"release:{ptr.value}")
                return True

            def _fake_call_hr(*_args: Any, **_kwargs: Any) -> int:
                """Return a failing HRESULT to short-circuit enumeration."""
                return -1

            monkeypatch.setattr(enum_mod.sys, "platform", ComGuardConstants.PLATFORM_WIN32)
            monkeypatch.setattr(enum_mod, "WindowsComApartmentScope", _fake_scope)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                staticmethod(lambda: ServiceResult.s_Ok(fake_enum)),
            )
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CallHr",
                staticmethod(_fake_call_hr),
            )
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_ReleaseCom",
                staticmethod(_fake_release),
            )

            res = WasapiLoopbackEnumerator().m_enumerate_render_devices()
            assert res.m_is_ok()
            assert res.m_get_data() == []
            assert events == ["com_enter", f"release:{fake_enum.value}", "com_exit"]
        except Exception:
            raise
        finally:
            pass

    def test_silent_render_keeper_start_releases_com_before_scope_exit(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """m_start must release enum_ptr before WindowsComApartmentScope exits."""
        try:
            events: list[str] = []
            fake_enum = ctypes.c_void_p(0x3003)

            @contextlib.contextmanager
            def _fake_scope() -> Generator[None, None, None]:
                """Record entry and exit around the fake COM apartment scope."""
                events.append("com_enter")
                try:
                    yield
                finally:
                    events.append("com_exit")

            def _fake_release(ptr: ctypes.c_void_p | None) -> bool:
                """Record pointer release events for lifetime ordering checks."""
                if ptr is not None and getattr(ptr, "value", None):
                    events.append(f"release:{ptr.value}")
                return True

            monkeypatch.setattr(keeper_mod.sys, "platform", ComGuardConstants.PLATFORM_WIN32)
            monkeypatch.setattr(keeper_mod, "WindowsComApartmentScope", _fake_scope)
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_CreateDeviceEnumerator",
                staticmethod(lambda: ServiceResult.s_Ok(fake_enum)),
            )
            monkeypatch.setattr(
                keeper_mod,
                "Audio_Resolve_Render_Client",
                lambda _e, _id: (None, None, 0),
            )
            monkeypatch.setattr(
                WasapiComVtableCaller,
                "s_ReleaseCom",
                staticmethod(_fake_release),
            )

            res = WasapiSilentRenderKeeper().m_start()
            assert res.m_is_err()
            assert events == ["com_enter", f"release:{fake_enum.value}", "com_exit"]
        except Exception:
            raise
        finally:
            pass
