"""Gate fade enumerations: the target forced over the gate decision."""

from enum import Enum, auto


class GateFadeForce(Enum):
    """Target the envelope fades to whatever the decision says, until it is reached."""

    NONE = auto()
    CLOSED = auto()
    OPEN = auto()
