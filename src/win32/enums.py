"""Enums of the Windows calls."""

from enum import IntEnum


class WindowMessage(IntEnum):
    """Numbers of the window messages the app sends and handles."""

    DESTROY = 0x0002
    PAINT = 0x000F
    CLOSE = 0x0010
    QUIT = 0x0012
    ERASE_BACKGROUND = 0x0014
    SET_CURSOR = 0x0020
    MOUSE_ACTIVATE = 0x0021
    COMMAND = 0x0111
    TIMER = 0x0113
    MOUSE_UP = 0x0202
    HOTKEY = 0x0312
