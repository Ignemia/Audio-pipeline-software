"""Enumeration of what a change of the engine config led to."""

from enum import Enum


class ReconfigureOutcome(Enum):
    """What a change of the engine config led to; all but the first three are errors."""

    APPLIED = "applied"  # the engine runs with the new config
    STAGED = "staged"  # the engine is off and starts with the new config
    WAITING = "waiting"  # the microphone is lost; its return starts the engine with the new config
    REFUSED = "refused"  # the config cannot work; nothing was changed
    DEFERRED = "deferred"  # the old worker is still busy; the restart comes later
    ROLLED_BACK = "rolled_back"  # the engine runs with the config it had before
    STOPPED = "stopped"  # not even the old config started; the reconnect pass tries again
