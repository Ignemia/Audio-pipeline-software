"""Streaming mean/variance normalisation of log-mel frames (no peak normalisation)."""

import numpy as np


class StreamingCmvn:
    """Per-band exponential running mean and variance, bias-corrected during the first frames.

    Only the spectral shape and the long-term level are removed; no per-frame peak scaling is
    applied, so whisper versus yell loudness differences stay visible to the detector.
    """

    DEFAULT_DECAY: float = 0.995
    VARIANCE_FLOOR: float = 1e-2

    def __init__(self, bands: int, decay: float = DEFAULT_DECAY) -> None:
        """Allocate the running statistics (decay per frame; 0.995 = 4 s at 50 frames/s)."""
        try:
            if bands <= 0 or not 0.0 < decay < 1.0:
                raise ValueError("invalid CMVN geometry")
            self.__m_decay: float = decay
            self.__m_mean: np.ndarray = np.zeros(bands, dtype=np.float32)
            self.__m_var: np.ndarray = np.zeros(bands, dtype=np.float32)
            self.__m_delta: np.ndarray = np.zeros(bands, dtype=np.float32)
            self.__m_frames: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize StreamingCmvn: {exc}") from exc
        finally:
            pass

    def m_normalize_into(self, features: np.ndarray, out: np.ndarray) -> bool:
        """Update the running statistics with one frame and write the normalised vector."""
        try:
            bands = self.__m_mean.shape[0]
            if features.shape[0] < bands or out.shape[0] < bands:
                return False
            frame_features = features[:bands]
            alpha = max(1.0 / (self.__m_frames + 1.0), 1.0 - self.__m_decay)
            np.subtract(frame_features, self.__m_mean, out=self.__m_delta)
            self.__m_mean += alpha * self.__m_delta
            self.__m_var *= 1.0 - alpha
            self.__m_var += (1.0 - alpha) * alpha * self.__m_delta * self.__m_delta
            self.__m_frames += 1
            np.subtract(frame_features, self.__m_mean, out=out[:bands])
            out[:bands] /= np.sqrt(self.__m_var + StreamingCmvn.VARIANCE_FLOOR)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_frame_count(self) -> int:
        """Return how many frames updated the statistics since the last reset."""
        try:
            return self.__m_frames
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the statistics."""
        try:
            self.__m_mean.fill(0.0)
            self.__m_var.fill(0.0)
            self.__m_frames = 0
            return True
        except Exception:
            return False
        finally:
            pass
