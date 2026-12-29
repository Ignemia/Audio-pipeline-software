"""Hardware package metadata descriptor."""

from src import PackageInfoBase, PackageStatus


class HardwarePackageInfo(PackageInfoBase):
    """Identity descriptor for the hardware profiling package."""

    PACKAGE_NAME: str = "src.hardware"
    STATUS: PackageStatus = PackageStatus.INITIALIZING  # nothing implemented yet
