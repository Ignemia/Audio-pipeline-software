"""Stable assignment of a speaker to one of the train, validation and test splits."""

import hashlib

from tools.vad_training.enums import DatasetSplit
from tools.vad_training.vad_training_constants import VadTrainingConstants


class SpeakerSplitter:
    """Keeps every speaker in exactly one split, so no voice is in two of them."""

    @staticmethod
    def s_SplitOf(speaker_id: str) -> DatasetSplit:
        """Return the split a stable hash gives the speaker, so speakers never cross splits."""
        try:
            buckets = VadTrainingConstants.SPLIT_BUCKETS
            bucket = int(hashlib.md5(speaker_id.encode("utf-8")).hexdigest(), 16) % buckets
            test_fraction = VadTrainingConstants.TEST_FRACTION
            if bucket < test_fraction * buckets:
                return DatasetSplit.TEST
            if bucket < (test_fraction + VadTrainingConstants.VAL_FRACTION) * buckets:
                return DatasetSplit.VALIDATION
            return DatasetSplit.TRAIN
        except Exception:
            return DatasetSplit.TRAIN
        finally:
            pass
