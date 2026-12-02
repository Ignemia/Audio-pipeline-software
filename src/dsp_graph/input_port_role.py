"""Input port role."""

from enum import Enum




class InputPortRole(Enum):
    """Named input terminal roles supporting single-input and 2-input ANC nodes."""

    MAIN = "main"
    ANC_REF = "anc"
