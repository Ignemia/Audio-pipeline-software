"""Layout, colours and fonts of the game-start warning."""


class GameWarningThemeConstants:
    """Colours come from ws-1-shell-canvas-nodes.styl; sizes are for 96 dpi."""

    WIDTH: int = 440
    HEIGHT: int = 240
    HEADER: tuple[int, int, int, int] = (0, 0, 440, 36)
    HEADER_LINE: tuple[int, int, int, int] = (0, 35, 440, 1)
    DOT: tuple[int, int, int, int] = (16, 14, 8, 8)
    HEADING: tuple[int, int, int, int] = (32, 8, 392, 20)
    MESSAGE: tuple[int, int, int, int] = (13, 47, 414, 42)
    NOTE: tuple[int, int, int, int] = (13, 93, 414, 20)
    BUTTONS: tuple[tuple[int, int, int, int], ...] = (
        (16, 122, 150, 46),
        (174, 122, 250, 46),
        (16, 176, 408, 46),
    )
    LABEL_TOP: int = 5
    HOTKEY_TOP: int = 25
    RADIUS: int = 6

    BACKGROUND: int = 0xFF161A23
    HEADER_COLOR: int = 0xFF12151D
    BORDER: int = 0xFF262C3B
    WARNING: int = 0xFFFB6340
    TEXT: int = 0xFFE2E8F0
    TEXT_MUTED: int = 0xFF8A96A8
    TEXT_ON_COLOR: int = 0xFFFFFFFF
    # Per button: fill, fill under the mouse, outline, label, hotkey.
    BUTTON_COLORS: tuple[tuple[int, int, int, int, int], ...] = (
        (0xFF1F2533, 0xFF2A3347, 0xFF404B64, TEXT, TEXT_MUTED),
        (0xFF7C4FE0, 0xFF8E64EE, 0xFF9A78F2, TEXT_ON_COLOR, 0xFFE9E1FF),
        (0xFFC42C4D, 0xFFDA3A5D, 0xFFF5365C, TEXT_ON_COLOR, 0xFFFFE3E9),
    )
    FONT_NAME: str = "Segoe UI"
    BOLD_FONT_NAME: str = "Segoe UI Semibold"
    # The window frame as 0x00BBGGRR: --border-hover.
    BORDER_COLOR: int = 0x00644B40
