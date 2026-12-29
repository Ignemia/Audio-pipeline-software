"""A detector run hop by hop over a whole clip, for the teacher and the benchmark alike."""

from typing import Any

import numpy as np

from src.dsp_nodes.speech_gate import VadOutputColumn


class ClipScorer:
    """Starts the detector afresh and feeds it every whole hop of a clip."""

    @staticmethod
    def s_SpeechPerHop(runner: Any, audio: np.ndarray) -> np.ndarray:
        """Return P(speech) of every whole hop of 16 kHz audio; NaN where it gives no answer.

        The hop length is the runner's own; the samples after the last whole hop are not scored.
        """
        try:
            runner.m_reset()
            samples = np.asarray(audio, dtype=np.float32)
            hop = int(runner.m_get_hop_samples())
            answer = np.zeros(len(VadOutputColumn), dtype=np.float32)
            speech = np.zeros(samples.shape[0] // hop, dtype=np.float32)
            for index in range(speech.shape[0]):
                runner.m_infer_into(samples[index * hop : (index + 1) * hop], answer)
                speech[index] = answer[VadOutputColumn.SPEECH]
            return speech
        except Exception as exc:
            raise RuntimeError(f"Scoring a clip failed: {exc}") from exc
        finally:
            pass
