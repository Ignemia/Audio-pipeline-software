"""Package descriptor for the application bootstrap and composition root subsystem."""

from src import PackageInfoBase


class AppPackageInfo(PackageInfoBase):
    """Package descriptor for the application bootstrap subsystem."""

    PACKAGE_NAME: str = "src.app"
