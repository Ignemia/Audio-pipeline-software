"""Mixes scenes once, turns them into band features and caches them."""

import multiprocessing
from pathlib import Path

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import LookbackInputs
from tools.app_log import AppLog
from tools.vad_training.formant_feature_store.utils import (
    Formant_Build_Scene,
    Formant_Init_Worker,
)
from tools.vad_training.formant_scene_mixer import FormantSceneMixer
from tools.vad_training.scene_mix import SceneMix


class FormantFeatureStore:
    """One npz file per split: features (scenes, hops, 16), labels and speaker bands.

    Lookback inputs are worked out while loading, by the code that the app uses.
    """

    def __init__(
        self, folder: Path, workers: int = 8, lookback_ms: tuple[float, ...] = (),
        mix: SceneMix | None = None,
    ) -> None:
        """Bind the cache folder, the times to look back, and which scenes to train with."""
        try:
            self.__m_folder: Path = Path(folder)
            self.__m_workers: int = max(1, workers)
            self.__m_lookback: tuple[float, ...] = tuple(lookback_ms)
            self.__m_mix: SceneMix = mix or SceneMix()
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantFeatureStore") from exc
        finally:
            pass

    def m_path(self, split: str) -> Path:
        """Return the cache file of a split."""
        try:
            return self.__m_folder / f"features_{split}.npz"
        except Exception as exc:
            raise RuntimeError("Invalid cache folder") from exc
        finally:
            pass

    def m_build(self, split: str, scenes: int, mixer: FormantSceneMixer) -> ServiceResult[str]:
        """Compute and save the features of `scenes` scenes; returns the file path."""
        try:
            if scenes <= 0:
                return ServiceResult.s_Err("Need at least one scene", StatusCode.INVALID_PARAMETER)
            if self.__m_workers == 1:
                Formant_Init_Worker(mixer)
                rows = [Formant_Build_Scene(index) for index in range(scenes)]
            else:
                with multiprocessing.Pool(
                    self.__m_workers, Formant_Init_Worker, (mixer,)
                ) as pool:
                    rows = pool.map(Formant_Build_Scene, range(scenes), chunksize=8)
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            path = self.m_path(split)
            np.savez(
                path,
                features=np.stack([row[0] for row in rows]),
                labels=np.stack([row[1] for row in rows]),
                bands=np.stack([row[2] for row in rows]),
            )
            return ServiceResult.s_Ok(str(path), f"{scenes} scenes")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Feature build failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_extend(self, bands: np.ndarray) -> np.ndarray:
        """Return the features (scenes, hops, 16) with their lookback inputs behind them."""
        try:
            if not self.__m_lookback:
                return bands
            scenes, hops, count = bands.shape
            inputs = LookbackInputs.s_Count(len(self.__m_lookback))
            heard = np.zeros((scenes, hops, inputs), dtype=np.float32)
            lookback = LookbackInputs(self.__m_lookback, (scenes,))
            now = np.zeros((scenes, inputs))
            for hop in range(hops):
                now[:, :count] = bands[:, hop]
                if not lookback.m_step(now):
                    raise ValueError("the scenes do not fit the lookback")
                heard[:, hop] = now
            return heard
        except Exception as exc:
            raise ValueError(f"no lookback: {exc}") from exc
        finally:
            pass

    def m_get(self, split: str) -> ServiceResult[tuple[np.ndarray, np.ndarray, np.ndarray]]:
        """Load features, labels and bands of a cached split."""
        try:
            path = self.m_path(split)
            if not path.is_file():
                return ServiceResult.s_Err(f"Not built yet: {path}", StatusCode.ERROR)
            with np.load(path) as stored:
                labels = stored["labels"]
                pick = self.__m_mix.m_pick(labels) if split == "train" else None
                parts = (stored["features"], labels, stored["bands"])
            if pick is not None:
                parts = tuple(part[pick] for part in parts)
            data = (self.m_extend(parts[0]), parts[1], parts[2])
            return ServiceResult.s_Ok(data, str(path))
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Feature load failed: {exc}", StatusCode.ERROR)
        finally:
            pass
