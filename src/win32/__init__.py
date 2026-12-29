"""Windows calls through ctypes, in one place; importing it is safe on every system."""

from src.win32.audio_thread_priority import AudioThreadPriority
from src.win32.com_guard_constants import ComGuardConstants
from src.win32.com_method_caller import ComMethodCaller
from src.win32.com_task_memory import ComTaskMemory
from src.win32.computer_facts import ComputerFacts
from src.win32.d3dkmt_open_adapter_struct import D3dkmtOpenAdapterStruct
from src.win32.d3dkmt_query_adapter_struct import D3dkmtQueryAdapterStruct
from src.win32.dxgi_adapter_desc_struct import DxgiAdapterDescStruct
from src.win32.enums import WindowMessage
from src.win32.foreground_window import ForegroundWindow
from src.win32.global_hotkey_listener import GlobalHotkeyListener
from src.win32.graphics_kernel import GraphicsKernel
from src.win32.guid_struct import GuidStruct
from src.win32.memory_status_ex_struct import MemoryStatusExStruct
from src.win32.named_event import NamedEvent
from src.win32.process_handle import ProcessHandle
from src.win32.process_power_throttling import ProcessPowerThrottling
from src.win32.process_priority_class import ProcessPriorityClass
from src.win32.windows_com_apartment_scope import ComApartmentResult, WindowsComApartmentScope

__all__ = [
    "AudioThreadPriority",
    "ComApartmentResult",
    "ComGuardConstants",
    "ComMethodCaller",
    "ComTaskMemory",
    "ComputerFacts",
    "D3dkmtOpenAdapterStruct",
    "D3dkmtQueryAdapterStruct",
    "DxgiAdapterDescStruct",
    "ForegroundWindow",
    "GlobalHotkeyListener",
    "GraphicsKernel",
    "GuidStruct",
    "MemoryStatusExStruct",
    "NamedEvent",
    "ProcessHandle",
    "ProcessPowerThrottling",
    "ProcessPriorityClass",
    "WindowMessage",
    "WindowsComApartmentScope",
]
