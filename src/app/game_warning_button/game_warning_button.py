"""One button of the game-start warning."""

from dataclasses import dataclass
from typing import ClassVar

from src.app.enums import GameWarningAction


@dataclass(frozen=True)
class GameWarningButton:
    """One button of the game-start warning: what it does, its label and its F-key."""

    # Ctrl+Shift+F-keys: Ctrl+Alt is AltGr, which types letters on many keyboards.
    MODIFIER_CONTROL: ClassVar[int] = 0x0002
    MODIFIER_SHIFT: ClassVar[int] = 0x0004
    MODIFIER_NO_REPEAT: ClassVar[int] = 0x4000  # a key held down reports only once
    HOTKEY_MODIFIERS: ClassVar[int] = MODIFIER_CONTROL | MODIFIER_SHIFT | MODIFIER_NO_REPEAT
    HOTKEY_PREFIX: ClassVar[str] = "Ctrl+Shift+F"  # the text of the modifiers above
    FIRST_FUNCTION_KEY_CODE: ClassVar[int] = 0x70  # the Windows key code of F1

    m_action: GameWarningAction
    m_label: str
    m_function_key: int  # 9 means F9

    def m_get_key_code(self) -> int:
        """Return the Windows key code of the F-key."""
        try:
            return self.FIRST_FUNCTION_KEY_CODE + self.m_function_key - 1
        except Exception:
            return 0
        finally:
            pass

    def m_get_hotkey_label(self) -> str:
        """Return the hotkey as the button shows it."""
        try:
            return f"{self.HOTKEY_PREFIX}{self.m_function_key}"
        except Exception:
            return ""
        finally:
            pass
