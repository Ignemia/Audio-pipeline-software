"""Stable assignment of a speaker to one of the train, validation and test splits."""

import hashlib

from tools.vad_training.vad_training_constants import VadTrainingConstants


class SpeakerSplitter:
    """Keeps every speaker in exactly one split, so no voice is in two of them."""

    @staticmethod
    def s_SplitOf(speaker_id: str) -> str:
        """Return 'train', 'val' or 'test' from a stable hash, so speakers never cross splits."""
        try:
            buckets = VadTrainingConstants.SPLIT_BUCKETS
            bucket = int(hashlib.md5(speaker_id.encode("utf-8")).hexdigest(), 16) % buckets
            test_fraction = VadTrainingConstants.TEST_FRACTION
            if bucket < test_fraction * buckets:
                return "test"
            if bucket < (test_fraction + VadTrainingConstants.VAL_FRACTION) * buckets:
                return "val"
            return "train"
        except Exception:
            return "train"
        finally:
            pass
