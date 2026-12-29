"""ComputerFacts against scripted Windows calls: processor name, cores and memory."""

import ctypes
import struct
import sys
from contextlib import nullcontext
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.dsp_core import DspBaseConstants
from src.win32 import ComputerFacts


class TestComputerFacts:
    """No test asks the computer it runs on."""

    # the real functions, taken before the tests' own answers replace them
    GET_MEMORY_MB = staticmethod(ComputerFacts.s_GetMemoryMb)
    GET_PROCESSOR_NAME = staticmethod(ComputerFacts.s_GetProcessorName)
    GET_CORE_CLASSES = staticmethod(ComputerFacts.s_GetCoreClasses)

    MEMORY_STATUS_BYTES: int = 64  # what Windows expects in MEMORYSTATUSEX.dwLength
    TOTAL_MB: int = 32000

    @staticmethod
    def c_Records(*levels: int) -> bytes:
        """Return what Windows writes: one record of 48 bytes per core."""
        try:
            return b"".join(struct.pack("=IIBB38x", 0, 48, 1, level) for level in levels)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Script(monkeypatch: pytest.MonkeyPatch, **calls: Any) -> bool:
        """Let kernel32 have these functions only."""
        try:
            libraries = {"kernel32": SimpleNamespace(**calls)}
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(ctypes, "WinDLL", libraries.__getitem__, raising=False)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("answer", "expected_mb"), [(1, TOTAL_MB), (0, 0)])
    def test_the_memory_is_the_one_windows_can_use(
        self, monkeypatch: pytest.MonkeyPatch, answer: int, expected_mb: int
    ) -> None:
        """Windows fills the structure only when its size is right; a refusal gives 0."""

        def fill(pointer: Any) -> int:
            """Write the total and the free memory."""
            try:
                status = pointer._obj  # ctypes.byref keeps the structure here
                assert status.Length == self.MEMORY_STATUS_BYTES
                status.TotalPhys = self.TOTAL_MB * DspBaseConstants.BYTES_PER_MB
                status.AvailPhys = DspBaseConstants.BYTES_PER_MB
                return answer
            except Exception:
                raise
            finally:
                pass

        try:
            self.c_Script(monkeypatch, GlobalMemoryStatusEx=fill)
            assert self.GET_MEMORY_MB() == expected_mb
        except Exception:
            raise
        finally:
            pass

    def test_the_processor_name_comes_from_the_registry(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Windows pads the name with blanks; without the entry the name is unknown."""
        try:
            registry = MagicMock()
            registry.OpenKey.return_value = nullcontext("the key")
            registry.QueryValueEx.return_value = ("Ryzen 5 3600 6-Core Processor   ", 1)
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setitem(sys.modules, "winreg", registry)
            assert self.GET_PROCESSOR_NAME() == "Ryzen 5 3600 6-Core Processor"
            registry.OpenKey.assert_called_once_with(
                registry.HKEY_LOCAL_MACHINE, ComputerFacts.PROCESSOR_KEY
            )
            registry.QueryValueEx.assert_called_once_with(
                "the key", ComputerFacts.PROCESSOR_NAME_VALUE
            )
            registry.OpenKey.side_effect = FileNotFoundError("no such key")
            assert self.GET_PROCESSOR_NAME() == ""
        except Exception:
            raise
        finally:
            pass

    def test_the_cores_are_asked_twice(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without a buffer Windows says how large it has to be, then it fills it."""
        records = self.c_Records(1, 1, 0)

        def query(relation: int, buffer: Any, size: Any) -> int:
            """Refuse without a buffer that is large enough, and name the size."""
            try:
                assert relation == ComputerFacts.RELATION_PROCESSOR_CORE
                is_filled = buffer is not None and size._obj.value >= len(records)
                size._obj.value = len(records)
                if is_filled:
                    ctypes.memmove(buffer, records, len(records))
                return int(is_filled)
            except Exception:
                raise
            finally:
                pass

        try:
            self.c_Script(monkeypatch, GetLogicalProcessorInformationEx=query)
            assert self.GET_CORE_CLASSES() == (1, 1, 0)
            self.c_Script(monkeypatch, GetLogicalProcessorInformationEx=lambda *_ask: 0)
            assert self.GET_CORE_CLASSES() == ()
        except Exception:
            raise
        finally:
            pass

    def test_core_records_of_windows(self) -> None:
        """One record per core; a list that is cut off gives nothing instead of half the cores."""
        try:
            records = self.c_Records(1, 1, 0)
            assert ComputerFacts.s_ReadCoreClasses(records) == (1, 1, 0)
            assert ComputerFacts.s_ReadCoreClasses(records[:-1]) == ()
            assert ComputerFacts.s_ReadCoreClasses(b"") == ()
        except Exception:
            raise
        finally:
            pass
