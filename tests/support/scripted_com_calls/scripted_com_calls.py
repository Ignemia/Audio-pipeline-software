"""Scripted stand-in for COM method calls: answers per interface and slot, records the order."""

import ctypes
from collections.abc import Callable
from typing import Any

import pytest

from src.audio import WasapiComVtableCaller
from src.win32 import ComTaskMemory

ComAnswer = Callable[[list[Any]], int]


class ScriptedComCalls:
    """No COM method, release or free of the real machine runs once installed."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Replace the calls, the releases and the freeing of COM memory."""
        try:
            self.m_calls: list[tuple[int, int]] = []
            self.m_released: list[int] = []
            self.__m_answers: dict[tuple[int, int], list[ComAnswer]] = {}
            monkeypatch.setattr(WasapiComVtableCaller, "s_CallHr", self.m_call)
            monkeypatch.setattr(WasapiComVtableCaller, "s_ReleaseCom", self.m_release)
            monkeypatch.setattr(ComTaskMemory, "s_Free", lambda _pointer: True)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Set(values: dict[int, object], hresult: int = 0) -> ComAnswer:
        """Build an answer that writes values into the by-reference arguments at these places."""
        try:

            def answer(arguments: list[Any]) -> int:
                """Fill the out parameters."""
                try:
                    for place, value in values.items():
                        arguments[place]._obj.value = value  # ctypes.byref keeps the object here
                    return hresult
                except Exception:
                    raise
                finally:
                    pass

            return answer
        except Exception:
            raise
        finally:
            pass

    def m_on(self, pointer: int, slot: int, *answers: ComAnswer) -> bool:
        """Script one method: the answers are used in order, the last one stays."""
        try:
            self.__m_answers[(pointer, slot)] = list(answers)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_call(
        self,
        pointer: ctypes.c_void_p,
        slot: int,
        _argument_types: list[Any],
        arguments: list[Any],
    ) -> int:
        """Record the call and answer it; a method without a script succeeds."""
        try:
            key = (pointer.value or 0, slot)
            self.m_calls.append(key)
            answers = self.__m_answers.get(key)
            if not answers:
                return 0
            answer = answers.pop(0) if len(answers) > 1 else answers[0]
            return answer(arguments)
        except Exception:
            raise
        finally:
            pass

    def m_release(self, pointer: ctypes.c_void_p | None) -> bool:
        """Record the release of a real pointer."""
        try:
            if pointer is not None and pointer.value:
                self.m_released.append(pointer.value)
            return True
        except Exception:
            raise
        finally:
            pass
