"""Basic/advanced node configuration mode."""

from enum import Enum




class NodeConfigMode(Enum):
    """Operational mode tier for nodes and workstation state."""

    BASIC = "basic"
    ADVANCED = "adv"
