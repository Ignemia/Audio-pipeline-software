"""The native warning uses the colours of the webapp's style tokens (M16)."""

import re
from pathlib import Path

from src.app.enums import GameWarningAction
from src.app.game_warning_theme_constants import GameWarningThemeConstants

STYLES = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src" / "styles"


class TestGameWarningTheme:
    """Static comparison of the Python colours with the Stylus tokens."""

    def test_colours_equal_the_style_tokens(self) -> None:
        """ARGB values and the BGR window border match their CSS variables."""
        try:
            styles = (STYLES / "sv-0-tokens.styl").read_text(encoding="utf-8")
            tokens = dict(re.findall(r"(--[\w-]+): #([0-9a-f]{6});", styles))
            theme = GameWarningThemeConstants
            dismiss = theme.BUTTON_COLORS[GameWarningAction.DISMISS]
            smaller = theme.BUTTON_COLORS[GameWarningAction.SMALLER_MODEL]
            never = theme.BUTTON_COLORS[GameWarningAction.NEVER_AGAIN]
            for name, colour in (
                ("--bg-panel", theme.BACKGROUND),
                ("--bg-control", dismiss[0]),
                ("--bg-chip", dismiss[1]),
                ("--bg-surface-header", theme.HEADER_COLOR),
                ("--status-warning", theme.WARNING),
                ("--border-default", theme.BORDER),
                ("--text-primary", theme.TEXT),
                ("--text-secondary", theme.TEXT_MUTED),
                ("--text-on-tile", theme.TEXT_ON_COLOR),
                ("--accent", smaller[0]),
                ("--accent-light", smaller[1]),
                ("--bg-chip", smaller[3]),
                ("--status-danger", never[0]),
                ("--tile-pink", never[1]),
                ("--bg-chip", never[3]),
            ):
                assert colour & 0xFFFFFF == int(tokens[name], 16), name
            red, green, blue = bytes.fromhex(tokens["--border-strong"])
            assert blue << 16 | green << 8 | red == theme.BORDER_COLOR
        except Exception:
            raise
        finally:
            pass
