"""Find an AI processor (NPU) in the Windows device list, without loading any runtime."""

import importlib
import sys
from collections.abc import Callable

from src.dsp_core import DspLog
from src.dsp_inference.inference_constants import InferenceConstants


class NpuProbe:
    """Only NPUs that a denoise model may run on: Intel, from Core Ultra 200 on."""

    def __init__(self, reader: Callable[[], tuple[tuple[str, str], ...]] | None = None) -> None:
        """reader replaces the registry in tests: (name, hardware id) of each NPU."""
        try:
            self.__m_reader: Callable[[], tuple[tuple[str, str], ...]] = (
                reader or NpuProbe.c_ReadRegistry
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize NpuProbe") from exc
        finally:
            pass

    @staticmethod
    def c_ReadRegistry() -> tuple[tuple[str, str], ...]:
        """Return the devices of the Windows class "Neural processors"."""
        found: list[tuple[str, str]] = []
        try:
            if sys.platform != "win32":
                return ()
            registry = importlib.import_module("winreg")
            with registry.OpenKey(
                registry.HKEY_LOCAL_MACHINE, InferenceConstants.NPU_CLASS_KEY
            ) as devices:
                for index in range(registry.QueryInfoKey(devices)[0]):
                    name = registry.EnumKey(devices, index)
                    if not name.isdigit():
                        continue
                    with registry.OpenKey(devices, name) as device:
                        title = str(registry.QueryValueEx(device, "DriverDesc")[0])
                        hardware = str(registry.QueryValueEx(device, "MatchingDeviceId")[0])
                        found.append((title, hardware.upper()))
            return tuple(found)
        except FileNotFoundError:
            return tuple(found)  # this computer has no such class or entry
        except Exception as exc:
            DspLog.s_Warning(
                InferenceConstants.MSG_NPU_LOOKUP_FAILED,
                InferenceConstants.LOG_COMPONENT,
                error=str(exc),
            )
            return tuple(found)
        finally:
            pass

    def m_find_name(self) -> str:
        """Return the name of a supported NPU, or an empty string."""
        try:
            for name, hardware in self.__m_reader():
                intel = InferenceConstants.NPU_INTEL_MARKER in hardware
                if intel and not any(old in hardware for old in InferenceConstants.NPU_TOO_OLD):
                    return name
            return ""
        except Exception:
            return ""
        finally:
            pass
