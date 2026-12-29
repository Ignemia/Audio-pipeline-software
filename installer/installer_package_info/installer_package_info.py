"""Installer and packaging metadata descriptor."""

from src import PackageInfoBase, PackageStatus


class InstallerPackageInfo(PackageInfoBase):
    """Identity descriptor for the installer and packaging package."""

    PACKAGE_NAME: str = "installer"
    STATUS: PackageStatus = PackageStatus.INITIALIZING  # nothing is packaged yet (M21)
