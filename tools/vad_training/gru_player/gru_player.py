"""Runs a stored GRU."""

from pathlib import Path
from typing import Any

from tools.vad_training.gru_stack import GruStack


class GruPlayer:
    """Number and width of the layers follow from the stored values."""

    SCENES_AT_ONCE: int = 256

    def __init__(self, torch: Any, stored: dict[str, Any], device: Any) -> None:
        """Build the layers and load the values."""
        try:
            self.__m_torch: Any = torch
            self.__m_stack: GruStack = GruStack.s_Open(torch, stored, device)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GruPlayer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Read(torch: Any, path: Path) -> dict[str, Any]:
        """Return the values in one of our own files."""
        try:
            return dict(torch.load(path, weights_only=False, map_location="cpu"))
        except Exception as exc:
            raise ValueError(f"GRU cannot be read: {exc}") from exc
        finally:
            pass

    def m_answers(self, sound: Any) -> Any:
        """Return (scenes, hops, outputs) values in (-1, 1) for (scenes, hops, bands)."""
        try:
            torch = self.__m_torch
            with torch.no_grad():
                return torch.cat([
                    self.__m_stack.m_forward(part.float())
                    for part in sound.split(self.SCENES_AT_ONCE)
                ])
        except Exception as exc:
            raise RuntimeError(f"GRU run failed: {exc}") from exc
        finally:
            pass
