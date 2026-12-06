"""Root package status enumerations."""

from enum import Enum


class PackageStatus(Enum):
    """Lifecycle status of a package or subsystem."""

    READY = "READY"
    INITIALIZING = "INITIALIZING"
    DEPRECATED = "DEPRECATED"

