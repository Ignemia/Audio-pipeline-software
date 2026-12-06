"""Build per-hop P(speech) sequences from labelled segments for scripted-runner tests."""

import numpy as np

from tests.support.labeled_speech_segment import LabeledSpeechSegment


class OracleProbabilityBuilder:
    """Oracle detector: p is high for hops whose centre lies inside a labelled segment."""

    @staticmethod
    def s_Build(
        segments: list[LabeledSpeechSegment],
        total_samples: int,
        sample_rate: int,
        hop_samples: int,
        latency_hops: int = 0,
        model_rate: int = 16000,
        speech_p: float = 0.95,
        silence_p: float = 0.02,
    ) -> np.ndarray:
        """Return one probability per model-rate hop, delayed by latency_hops (detector latency)."""
        try:
            duration_s = total_samples / float(sample_rate)
            hop_s = hop_samples / float(model_rate)
            hops = int(duration_s / hop_s) + 1
            centres = (np.arange(hops) + 0.5) * hop_s
            probs = np.full(hops, silence_p, dtype=np.float32)
            for seg in segments:
                inside = (centres >= seg.m_start_s) & (centres < seg.m_end_s)
                probs[inside] = speech_p
            if latency_hops > 0:
                probs = np.concatenate(
                    (np.full(latency_hops, silence_p, dtype=np.float32), probs[:-latency_hops])
                )
            return probs
        except Exception:
            raise
        finally:
            pass
