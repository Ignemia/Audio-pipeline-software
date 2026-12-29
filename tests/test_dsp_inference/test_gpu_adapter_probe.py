"""GpuAdapterProbe: vendor mapping, copies of a card and safe behaviour off Windows (M16)."""

import ctypes
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_core import DspBaseConstants
from src.dsp_inference import (
    GpuAdapterInfo,
    GpuAdapterProbe,
    GpuVendor,
    InferenceConstants,
)
from src.dsp_inference.gpu_bus_locator import GpuBusLocator
from src.win32 import ComMethodCaller, GraphicsKernel


class TestGpuAdapterProbe:
    """Hardware detection drives which devices the app offers; DXGI is scripted."""

    LIST_ADAPTERS = staticmethod(GpuAdapterProbe.m_list_adapters)  # before the tests' own answer
    FACTORY: int = 99
    NOT_FOUND: int = -2005270526  # DXGI_ERROR_NOT_FOUND ends the list
    MICROSOFT: int = InferenceConstants.PCI_VENDOR_MICROSOFT
    SOFTWARE: int = InferenceConstants.DXGI_FLAG_SOFTWARE
    # name, vendor, device, subsystem, memory in MB, flags
    ADAPTERS: tuple[tuple[str, int, int, int, int, int], ...] = (
        ("GeForce RTX 3060 ", 0x10DE, 0x2504, 0x14581234, 12288, 0),
        ("Microsoft Basic Render Driver", MICROSOFT, 0x8C, 0, 0, 0),
        ("Radeon RX 6600", 0x1002, 0x73FF, 1, 8192, 0),
        ("Some software driver", 0x1002, 1, 1, 0, SOFTWARE),
    )

    @classmethod
    def c_ScriptDxgi(cls, monkeypatch: pytest.MonkeyPatch) -> list[int]:
        """Let DXGI list ADAPTERS under the pointers 1, 2, ..; return the released pointers."""
        released: list[int] = []

        def create_factory(_interface: object, factory: Any) -> int:
            """Hand out the factory."""
            try:
                factory._obj.value = cls.FACTORY  # ctypes.byref keeps the object here
                return 0
            except Exception:
                raise
            finally:
                pass

        def call(pointer: Any, slot: int, _types: object, arguments: list[Any]) -> int:
            """Answer EnumAdapters1 of the factory and GetDesc1 of an adapter."""
            try:
                if pointer.value == cls.FACTORY:
                    assert slot == GpuAdapterProbe.SLOT_ENUM_ADAPTERS1
                    index, adapter = arguments
                    if index >= len(cls.ADAPTERS):
                        return cls.NOT_FOUND
                    adapter._obj.value = index + 1
                    return 0
                assert slot == GpuAdapterProbe.SLOT_GET_DESC1
                name, vendor, device, subsystem, memory_mb, flags = cls.ADAPTERS[pointer.value - 1]
                description = arguments[0]._obj
                description.Description = name
                description.VendorId = vendor
                description.DeviceId = device
                description.SubSysId = subsystem
                description.DedicatedVideoMemory = memory_mb * DspBaseConstants.BYTES_PER_MB
                description.LuidLow = pointer.value
                description.Flags = flags
                return 0
            except Exception:
                raise
            finally:
                pass

        try:
            library = SimpleNamespace(dxgi=SimpleNamespace(CreateDXGIFactory1=create_factory))
            slots = {1: (1, 0, 0), 3: (2, 0, 0)}
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(ctypes, "windll", library, raising=False)
            monkeypatch.setattr(ComMethodCaller, "s_CallHr", call)
            monkeypatch.setattr(
                ComMethodCaller, "s_ReleaseCom", lambda pointer: not released.append(pointer.value)
            )
            monkeypatch.setattr(
                GraphicsKernel, "s_AdapterAddress", lambda luid_low, _luid_high: slots[luid_low]
            )
            return released
        except Exception:
            raise
        finally:
            pass

    def test_vendors_and_listing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Known PCI ids map to their vendor; every card is listed once, software is not."""
        try:
            assert GpuAdapterProbe.c_VendorFromPciId(0x10DE) == GpuVendor.NVIDIA
            assert GpuAdapterProbe.c_VendorFromPciId(0x1002) == GpuVendor.AMD
            assert GpuAdapterProbe.c_VendorFromPciId(0x1234) == GpuVendor.OTHER
            released = self.c_ScriptDxgi(monkeypatch)
            probe = GpuAdapterProbe()
            cards = self.LIST_ADAPTERS(probe)
            assert [
                (card.m_index, card.m_name, card.m_vendor, card.m_vram_mb, card.m_model_key)
                for card in cards
            ] == [
                (0, "GeForce RTX 3060", GpuVendor.NVIDIA, 12288, "10de-2504-14581234"),
                (2, "Radeon RX 6600", GpuVendor.AMD, 8192, "1002-73ff-00000001"),
            ]
            assert [card.m_bus for card in cards] == [(1, 0, 0), (2, 0, 0)]
            assert released == [1, 2, 3, 4, self.FACTORY] and not probe.m_has_failed()
        except Exception:
            raise
        finally:
            pass

    def test_one_card_listed_twice_is_one_card(self) -> None:
        """The same slot is one card; another slot, or another name, is another card."""
        try:

            def card(name: str, bus: tuple[int, int, int] | None) -> GpuAdapterInfo:
                """Return an NVIDIA card with this name in this slot."""
                return GpuAdapterInfo(0, name, GpuVendor.NVIDIA, 8000, bus=bus)

            same = GpuAdapterProbe.c_IsSameCard
            assert same(card("A", (1, 0, 0)), card("A", (1, 0, 0)))
            assert not same(card("A", (1, 0, 0)), card("A", (2, 0, 0)))
            assert same(card("A", None), card("A", (2, 0, 0)))
            assert not same(card("A", None), card("B", None))
            # A virtual display (SuperDisplay) copies the card's name but has no slot.
            assert GpuBusLocator.c_ToSlot(0, 0xFFFF, 0xFFFF) is None
            real, twin, copy = card("A", (1, 0, 0)), card("A", (2, 0, 0)), card("A", None)
            assert GpuAdapterProbe.c_WithoutCopies([copy, real]) == (real,)
            assert GpuAdapterProbe.c_WithoutCopies([real, copy, twin]) == (real, twin)
        except Exception:
            raise
        finally:
            pass
