"""Processor name, cores and memory as Windows gives them."""

import ctypes
import sys

from src.dsp_core import DspBaseConstants
from src.win32.memory_status_ex_struct import MemoryStatusExStruct


class ComputerFacts:
    """Needs no administrator rights; a value that cannot be read is 0 or empty."""

    PROCESSOR_KEY: str = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
    PROCESSOR_NAME_VALUE: str = "ProcessorNameString"
    # SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX, one record per core: relationship and size of the
    # record (4 bytes each), then the flags and the efficiency class (1 byte each).
    RELATION_PROCESSOR_CORE: int = 0
    RECORD_SIZE_OFFSET: int = 4
    EFFICIENCY_CLASS_OFFSET: int = 9

    @staticmethod
    def s_GetMemoryMb() -> int:
        """Return the memory Windows can use, in MB."""
        try:
            if sys.platform != "win32":
                return 0
            status = MemoryStatusExStruct()
            status.Length = ctypes.sizeof(status)
            if not ctypes.WinDLL("kernel32").GlobalMemoryStatusEx(ctypes.byref(status)):
                return 0
            return int(status.TotalPhys // DspBaseConstants.BYTES_PER_MB)
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_GetProcessorName() -> str:
        """Return the name the processor gives itself."""
        try:
            if sys.platform != "win32":
                return ""
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ComputerFacts.PROCESSOR_KEY) as key:
                name, _ = winreg.QueryValueEx(key, ComputerFacts.PROCESSOR_NAME_VALUE)
            return str(name).strip()
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_GetCoreClasses() -> tuple[int, ...]:
        """Return the efficiency class of every core; the faster cores have the higher one."""
        try:
            if sys.platform != "win32":
                return ()
            query = ctypes.WinDLL("kernel32").GetLogicalProcessorInformationEx
            size = ctypes.c_uint32(0)
            query(ComputerFacts.RELATION_PROCESSOR_CORE, None, ctypes.byref(size))
            if size.value == 0:
                return ()
            records = ctypes.create_string_buffer(size.value)
            if not query(ComputerFacts.RELATION_PROCESSOR_CORE, records, ctypes.byref(size)):
                return ()
            return ComputerFacts.s_ReadCoreClasses(records.raw[: size.value])
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_ReadCoreClasses(records: bytes) -> tuple[int, ...]:
        """Return the efficiency class in each record; nothing when a record is cut off."""
        try:
            classes: list[int] = []
            start = 0
            while start < len(records):
                size_at = start + ComputerFacts.RECORD_SIZE_OFFSET
                size = int.from_bytes(records[size_at : size_at + 4], sys.byteorder)
                class_at = start + ComputerFacts.EFFICIENCY_CLASS_OFFSET
                if size <= ComputerFacts.EFFICIENCY_CLASS_OFFSET or start + size > len(records):
                    return ()
                classes.append(records[class_at])
                start += size
            return tuple(classes)
        except Exception:
            return ()
        finally:
            pass
