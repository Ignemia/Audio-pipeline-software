"""Today's scenes, asked only one question: is this my sound?"""

from pathlib import Path

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from tools.vad_training.formant_feature_store import FormantFeatureStore


class SpecialistFeatureStore(FormantFeatureStore):
    """The same features; the specialist's sound becomes the only voice, all others silence.

    For the noise specialist the moments without any voice are what it must recognise.
    """

    def __init__(self, folder: Path, kind: VoiceKind) -> None:
        """Bind the cache folder and the sound to recognise."""
        try:
            super().__init__(folder)
            self.__m_kind: VoiceKind = VoiceKind(kind)
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistFeatureStore") from exc
        finally:
            pass

    def m_get(self, split: str) -> ServiceResult[tuple[np.ndarray, np.ndarray, np.ndarray]]:
        """Load a cached split with the labels of this specialist."""
        try:
            loaded = super().m_get(split)
            data = loaded.m_get_data()
            if loaded.m_is_err() or data is None:
                return loaded
            features, labels, bands = data
            mine = (labels == int(self.__m_kind)).astype(labels.dtype) * int(VoiceKind.SPEECH)
            return ServiceResult.s_Ok(
                (features, mine.astype(labels.dtype), bands), loaded.m_get_message()
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Feature load failed: {exc}", StatusCode.ERROR)
        finally:
            pass
