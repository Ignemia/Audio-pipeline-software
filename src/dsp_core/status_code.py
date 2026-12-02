"""Operation status codes shared by every library."""

from enum import Enum




class StatusCode(Enum):
    """Operation status codes mirroring Rust's Result/Error semantics."""

    OK = "OK"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INVALID_PARAMETER = "INVALID_PARAMETER"
    BYPASSED = "BYPASSED"
