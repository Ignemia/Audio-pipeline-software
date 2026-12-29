"""Outcome of a design request of the eq node."""

from enum import Enum, auto


class EqRequestOutcome(Enum):
    """What became of the wish to design the current settings."""

    SUBMITTED = auto()  # designed, or handed to the design thread
    FOLLOWS_ANOTHER = auto()  # an audition copy reads the designs of its original
    LISTS_DISAGREE = auto()  # the band lists do not fit together yet
    UNCHANGED = auto()  # these settings were requested before and did not fail
    FAILED = auto()  # logged; the next change or batch tries again
