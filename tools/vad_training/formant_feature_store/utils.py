"""Per-hop features and worker processes scoped to FormantFeatureStore."""

import numpy as np

from src.dsp_math import FormantBandAnalyzer
from tools.app_log import AppLog
from tools.vad_training.formant_scene_mixer import FormantSceneMixer
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K

WORKER_MIXER: list[FormantSceneMixer] = []


def Formant_Scene_Features(audio: np.ndarray) -> np.ndarray:
    """Return (hops, 16) exactly as the app computes them: same analyzer, same rolling frame."""
    try:
        analyzer = FormantBandAnalyzer()
        frame = np.zeros(K.FRAME_SAMPLES, dtype=np.float32)
        hops = audio.shape[0] // K.HOP_SAMPLES
        features = np.zeros((hops, K.BAND_COUNT))
        for hop in range(hops):
            frame[: -K.HOP_SAMPLES] = frame[K.HOP_SAMPLES :]
            frame[-K.HOP_SAMPLES :] = audio[hop * K.HOP_SAMPLES : (hop + 1) * K.HOP_SAMPLES]
            if not analyzer.m_process_into(frame, features[hop]):
                features[hop] = 0.0
        return features.astype(np.float32)
    except Exception as exc:
        raise RuntimeError(f"feature computation failed: {exc}") from exc
    finally:
        pass


def Formant_Init_Worker(mixer: FormantSceneMixer) -> bool:
    """Give a worker process its own copy of the mixer."""
    try:
        WORKER_MIXER.clear()
        WORKER_MIXER.append(mixer)
        return True
    except Exception as exc:
        return AppLog.s_Handled(exc, False)
    finally:
        pass


def Formant_Build_Scene(index: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mix one scene in a worker and return features, labels and bands."""
    try:
        result = WORKER_MIXER[0].m_make_scene(index)
        data = result.m_get_data()
        if result.m_is_err() or data is None:
            raise RuntimeError(result.m_get_message())
        audio, labels, bands = data
        return Formant_Scene_Features(audio), labels, bands.astype(np.float32)
    except Exception as exc:
        raise RuntimeError(f"scene {index} failed: {exc}") from exc
    finally:
        pass
