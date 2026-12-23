"""One button of the game-start warning."""

from dataclasses import dataclass

from src.app.enums import GameWarningAction


@dataclass(frozen=True)
class GameWarningButton:
    """One button of the game-start warning: what it does, its texts and its hotkey."""

    m_action: GameWarningAction
    m_label: str
    m_hotkey_label: str
    m_key_code: int
