"""List graphics adapters through DXGI, in the order DirectML uses for device ids."""

import ctypes
import sys
from typing import Any

from src.dsp_inference.enums import GpuVendor
from src.dsp_inference.gpu_adapter_info import GpuAdapterInfo
from src.dsp_inference.gpu_bus_locator import GpuBusLocator
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import ComMethodCaller, GuidStruct


class GpuAdapterProbe:
    """Hardware adapters only; empty on anything but Windows or on any DXGI failure."""

    SLOT_ENUM_ADAPTERS1: int = 12
    SLOT_GET_DESC1: int = 10

    def __init__(self) -> None:
        """No state; every call re-enumerates so a changed adapter is seen."""
        try:
            self.__m_platform: str = sys.platform
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuAdapterProbe") from exc
        finally:
            pass

    @staticmethod
    def s_VendorFromPciId(vendor_id: int) -> GpuVendor:
        """Map a PCI vendor id."""
        try:
            known = {
                InferenceConstants.PCI_VENDOR_NVIDIA: GpuVendor.NVIDIA,
                InferenceConstants.PCI_VENDOR_AMD: GpuVendor.AMD,
                InferenceConstants.PCI_VENDOR_INTEL: GpuVendor.INTEL,
            }
            return known.get(vendor_id, GpuVendor.OTHER)
        except Exception:
            return GpuVendor.OTHER
        finally:
            pass

    @staticmethod
    def c_Describe(adapter: Any, index: int) -> GpuAdapterInfo | None:
        """Read DXGI_ADAPTER_DESC1; software adapters give None."""
        try:

            class Desc(ctypes.Structure):
                """DXGI_ADAPTER_DESC1 layout."""

                _fields_ = [
                    ("Description", ctypes.c_wchar * 128),
                    ("VendorId", ctypes.c_uint),
                    ("DeviceId", ctypes.c_uint),
                    ("SubSysId", ctypes.c_uint),
                    ("Revision", ctypes.c_uint),
                    ("DedicatedVideoMemory", ctypes.c_size_t),
                    ("DedicatedSystemMemory", ctypes.c_size_t),
                    ("SharedSystemMemory", ctypes.c_size_t),
                    ("LuidLow", ctypes.c_uint),
                    ("LuidHigh", ctypes.c_long),
                    ("Flags", ctypes.c_uint),
                ]

            desc = Desc()
            got = ComMethodCaller.s_CallHr(
                adapter,
                GpuAdapterProbe.SLOT_GET_DESC1,
                [ctypes.POINTER(Desc)],
                [ctypes.byref(desc)],
            )
            if got != 0:
                return None
            if (
                desc.Flags & InferenceConstants.DXGI_FLAG_SOFTWARE
                or desc.VendorId == InferenceConstants.PCI_VENDOR_MICROSOFT
            ):
                return None
            return GpuAdapterInfo(
                index,
                str(desc.Description).strip(),
                GpuAdapterProbe.s_VendorFromPciId(desc.VendorId),
                int(desc.DedicatedVideoMemory // InferenceConstants.BYTES_PER_MB),
                f"{desc.VendorId:04x}-{desc.DeviceId:04x}-{desc.SubSysId:08x}",
                GpuBusLocator.s_Locate(desc.LuidLow, desc.LuidHigh),
            )
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_IsSameCard(one: GpuAdapterInfo, other: GpuAdapterInfo) -> bool:
        """Return True for one card listed twice; two equal cards sit in different slots."""
        try:
            if (one.m_name, one.m_vram_mb) != (other.m_name, other.m_vram_mb):
                return False
            return one.m_bus is None or other.m_bus is None or one.m_bus == other.m_bus
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_WithoutCopies(listed: list[GpuAdapterInfo]) -> tuple[GpuAdapterInfo, ...]:
        """Drop second listings of a card, keeping the entry whose slot is known."""
        try:
            kept: list[GpuAdapterInfo] = []
            for card in sorted(listed, key=lambda item: item.m_bus is None):
                if not any(GpuAdapterProbe.s_IsSameCard(card, seen) for seen in kept):
                    kept.append(card)
            return tuple(sorted(kept, key=lambda item: item.m_index))
        except Exception:
            return tuple(listed)
        finally:
            pass

    def m_list_adapters(self) -> tuple[GpuAdapterInfo, ...]:
        """Return the hardware adapters, or nothing when they cannot be listed."""
        factory = ctypes.c_void_p()
        found: list[GpuAdapterInfo] = []
        try:
            if self.__m_platform != "win32":
                return ()
            dxgi = ctypes.windll.dxgi
            guid = GuidStruct.s_FromUuidStr(InferenceConstants.DXGI_IID_FACTORY1)
            if dxgi.CreateDXGIFactory1(ctypes.byref(guid), ctypes.byref(factory)) != 0:
                return ()
            for index in range(InferenceConstants.DXGI_MAX_ADAPTERS):
                adapter = ctypes.c_void_p()
                listed = ComMethodCaller.s_CallHr(
                    factory,
                    GpuAdapterProbe.SLOT_ENUM_ADAPTERS1,
                    [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)],
                    [index, ctypes.byref(adapter)],
                )
                if listed != 0:
                    break
                info = GpuAdapterProbe.c_Describe(adapter, index)
                ComMethodCaller.s_ReleaseCom(adapter)
                if info is not None:
                    found.append(info)
            return GpuAdapterProbe.s_WithoutCopies(found)
        except Exception:
            return GpuAdapterProbe.s_WithoutCopies(found)
        finally:
            ComMethodCaller.s_ReleaseCom(factory)
