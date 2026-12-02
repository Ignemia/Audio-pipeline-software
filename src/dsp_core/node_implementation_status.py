"""Implementation maturity of a node."""

from enum import Enum




class NodeImplementationStatus(Enum):
    """Implementation maturity of a node used for test-environment gating."""

    IMPLEMENTED = "implemented"
    PASSTHROUGH_STUB = "passthrough_stub"
