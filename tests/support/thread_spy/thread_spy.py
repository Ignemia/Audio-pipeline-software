"""Monkeypatch spy recording executing thread names for a method."""

import threading
from typing import Any

import pytest


class ThreadSpy:
    """Records which thread runs a controller or hydrator method, then calls the original."""

    def __init__(self) -> None:
        """Initialize recorded thread-name list."""
        try:
            self.m_thread_names: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_install(self, monkeypatch: pytest.MonkeyPatch, owner: type, attr: str) -> bool:
        """Patch ``owner.<attr>`` to record executing thread names before delegating."""
        try:
            original = getattr(owner, attr)
            spy = self

            def wrapper(instance: Any, *args: Any, **kwargs: Any) -> Any:
                """Append caller thread name and invoke wrapped original method."""
                try:
                    spy.m_thread_names.append(threading.current_thread().name)
                    return original(instance, *args, **kwargs)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(owner, attr, wrapper)
            return True
        except Exception:
            raise
        finally:
            pass
