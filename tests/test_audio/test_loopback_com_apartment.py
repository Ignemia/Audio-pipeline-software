"""The speaker stream lives in one COM apartment of one thread (QUALITY-AUDIO-23)."""

import contextlib
import threading
from collections.abc import Generator

import pytest

from src.audio import LoopbackReferenceService
from src.audio.loopback_capture_link import loopback_capture_link as link_mod
from tests.support.scripted_loopback_factory import ScriptedLoopbackFactory
from tests.support.scripted_loopback_stream import ScriptedLoopbackStream


class TestLoopbackComApartment:
    """COM interface pointers are valid only while the apartment that made them is open."""

    def test_open_read_and_close_share_the_apartment(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every call to Windows comes from the capture thread, between enter and exit."""
        try:
            apartments: set[int] = set()
            calls: list[tuple[str, bool]] = []
            has_read = threading.Event()

            @contextlib.contextmanager
            def fake_scope() -> Generator[None, None, None]:
                """Open an apartment for this thread; a nested one would hide a missing one."""
                apartments.add(threading.get_ident())
                try:
                    yield
                finally:
                    apartments.discard(threading.get_ident())

            def watch(owner: type, name: str) -> bool:
                """Note for each call whether its thread has an apartment."""
                original = getattr(owner, name)

                def watched(*args: object) -> object:
                    """Note the call, then forward it."""
                    calls.append((name, threading.get_ident() in apartments))
                    if name == "m_read_packet":
                        has_read.set()
                    return original(*args)

                monkeypatch.setattr(owner, name, watched)
                return True

            monkeypatch.setattr(link_mod, "WindowsComApartmentScope", fake_scope)
            watch(ScriptedLoopbackFactory, "m_open_loopback")
            for name in ("m_start", "m_keep_speakers_awake", "m_read_packet", "m_close"):
                watch(ScriptedLoopbackStream, name)
            service = LoopbackReferenceService(factory=ScriptedLoopbackFactory())
            try:
                assert service.m_start_capture(ScriptedLoopbackFactory.HEADSET).m_is_ok()
                assert has_read.wait(30.0)
            finally:
                assert service.m_stop()
            assert {name for name, _ in calls} == {
                "m_open_loopback",
                "m_start",
                "m_keep_speakers_awake",
                "m_read_packet",
                "m_close",
            }
            assert [name for name, is_inside in calls if not is_inside] == []
        except Exception:
            raise
        finally:
            pass
