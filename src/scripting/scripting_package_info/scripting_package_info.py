"""Scripting sandbox package metadata descriptor."""

from src import PackageInfoBase, PackageStatus


class ScriptingPackageInfo(PackageInfoBase):
    """Identity descriptor for the user DSP scripting sandbox package."""

    PACKAGE_NAME: str = "src.scripting"
    STATUS: PackageStatus = PackageStatus.INITIALIZING  # nothing implemented yet
