"""Runs a stored GRU."""

from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class GruPlayer:
    """Size and number of layers follow from the stored values."""

    SCENES_AT_ONCE: int = 256

    def __init__(self, torch: Any, stored: dict[str, Any], device: Any) -> None:
        """Build the modules and load the values."""
        try:
            self.__m_torch: Any = torch
            units = stored["head"]["weight"].shape[1]
            layers = sum(1 for name in stored["gru"] if name.startswith("weight_ih"))
            self.__m_gru: Any = torch.nn.GRU(K.BAND_COUNT, units, layers, batch_first=True)
            self.__m_head: Any = torch.nn.Linear(units, N.OUTPUT_COUNT)
            for module, name in ((self.__m_gru, "gru"), (self.__m_head, "head")):
                module.load_state_dict(stored[name])
                module.to(device)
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
        """Return (scenes, hops, 11) values in (-1, 1) for (scenes, hops, bands)."""
        try:
            torch = self.__m_torch
            with torch.no_grad():
                return torch.cat([
                    torch.tanh(self.__m_head(self.__m_gru(part.float())[0]))
                    for part in sound.split(self.SCENES_AT_ONCE)
                ])
        except Exception as exc:
            raise RuntimeError(f"GRU run failed: {exc}") from exc
        finally:
            pass
