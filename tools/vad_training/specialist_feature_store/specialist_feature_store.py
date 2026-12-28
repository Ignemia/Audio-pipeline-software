"""Today's scenes, asked only one question: is this my sound?"""

from pathlib import Path

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.scene_mix import SceneMix


class SpecialistFeatureStore(FormantFeatureStore):
    """The same features; the labels say what the specialist has to do.

    MINE is its own sound. 0 is noise, and minus a VoiceKind another voice: both are refused, but
    they do not count the same. For the noise specialist the moments without any voice are MINE.
    NOT_ASKED are the first moments of another voice, when nobody can tell which one it is.
    """

    MINE: int = 1
    NOT_ASKED: int = -9
    PAUSE_HOPS: int = 15  # a shorter pause (300 ms) does not begin a voice anew

    def __init__(
        self, folder: Path, kind: VoiceKind, lookback_ms: tuple[float, ...] = (),
        apart_ms: float = 0.0, mix: SceneMix | None = None,
    ) -> None:
        """Bind the cache folder, the sound to recognise, and when voices must be told apart."""
        try:
            super().__init__(folder, lookback_ms=lookback_ms, mix=mix)
            self.__m_kind: VoiceKind = VoiceKind(kind)
            self.__m_apart: float = apart_ms
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistFeatureStore") from exc
        finally:
            pass

    @staticmethod
    def s_Since(labels: np.ndarray) -> np.ndarray:
        """Return for how many hops the voice of each moment is heard already, (scenes, hops)."""
        try:
            hops = np.arange(labels.shape[1])
            since = np.zeros(labels.shape, dtype=np.int64)
            for kind in set(VoiceKind) - {VoiceKind.NONE}:
                here = labels == int(kind)
                last = np.maximum.accumulate(np.where(here, hops, -labels.shape[1]), axis=1)
                before = np.full(labels.shape, -labels.shape[1])
                before[:, 1:] = last[:, :-1]
                fresh = here & (hops - before > SpecialistFeatureStore.PAUSE_HOPS)
                began = np.maximum.accumulate(np.where(fresh, hops, 0), axis=1)
                since = np.where(here, hops - began, since)
            return since
        except Exception as exc:
            raise ValueError(f"voices cannot be followed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Labels(labels: np.ndarray, kind: VoiceKind, apart_ms: float) -> np.ndarray:
        """Return the specialist's labels for the usual ones."""
        try:
            own = labels == int(kind)
            made = np.where(own, SpecialistFeatureStore.MINE, -labels.astype(np.int8))
            if kind != VoiceKind.NONE:
                early = SpecialistFeatureStore.s_Since(labels) * N.HOP_MS < apart_ms
                made[(labels > 0) & ~own & early] = SpecialistFeatureStore.NOT_ASKED
            return made.astype(np.int8)
        except Exception as exc:
            raise ValueError(f"no labels: {exc}") from exc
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
            mine = self.s_Labels(labels, self.__m_kind, self.__m_apart)
            return ServiceResult.s_Ok((features, mine, bands), loaded.m_get_message())
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Feature load failed: {exc}", StatusCode.ERROR)
        finally:
            pass
