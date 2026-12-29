"""The features of the ResonantVAD-CNN, the same in the app and in training."""

import numpy as np

from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate.resonant_cnn_constants import ResonantCnnConstants
from src.dsp_nodes.speech_gate.streaming_cmvn import StreamingCmvn


class CnnFeatureFrontEnd:
    """Hop by hop: sliding window -> log-mel bands -> streaming CMVN."""

    def __init__(self) -> None:
        """Pre-allocate the window, the mel bank and the normalisation statistics."""
        try:
            self.__m_mel: MelFilterbank = MelFilterbank(
                sample_rate=ResonantCnnConstants.SAMPLE_RATE,
                n_fft=ResonantCnnConstants.FRAME_SAMPLES,
                n_mels=ResonantCnnConstants.N_MELS,
            )
            self.__m_cmvn: StreamingCmvn = StreamingCmvn(ResonantCnnConstants.N_MELS)
            self.__m_frame: np.ndarray = np.zeros(
                ResonantCnnConstants.FRAME_SAMPLES, dtype=np.float32
            )
            self.__m_bands: np.ndarray = np.zeros(ResonantCnnConstants.N_MELS, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize CnnFeatureFrontEnd") from exc
        finally:
            pass

    def m_push_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Advance the window by one hop of 16 kHz audio and write its features into out."""
        try:
            keep = ResonantCnnConstants.FRAME_SAMPLES - ResonantCnnConstants.HOP_SAMPLES
            frame = self.__m_frame
            frame[:keep] = frame[ResonantCnnConstants.HOP_SAMPLES :]
            np.copyto(frame[keep:], hop[: ResonantCnnConstants.HOP_SAMPLES], casting="unsafe")
            if not self.__m_mel.m_process_into(frame, self.__m_bands):
                raise RuntimeError("the mel spectrum failed")
            if not self.__m_cmvn.m_normalize_into(self.__m_bands, out):
                raise RuntimeError("the feature normalisation failed")
            return True
        except Exception as exc:
            raise RuntimeError(f"Computing the features failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the window and the normalisation statistics."""
        try:
            self.__m_frame.fill(0.0)
            return self.__m_cmvn.m_reset()
        except Exception:
            return False
        finally:
            pass
