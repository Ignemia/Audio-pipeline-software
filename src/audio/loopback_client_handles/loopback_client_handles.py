"""Handles of an initialized loopback IAudioClient."""

import ctypes
from dataclasses import dataclass


@dataclass(frozen=True)
class LoopbackClientHandles:
    """An initialized loopback IAudioClient and its wake-up event."""

    m_client: ctypes.c_void_p
    m_event_handle: ctypes.c_void_p | None = None  # None: the capture polls for packets
