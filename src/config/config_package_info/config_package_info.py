"""Configuration package metadata descriptor."""

from src import PackageInfoBase


class ConfigPackageInfo(PackageInfoBase):
    """Identity descriptor for the user configuration and state store package."""

    PACKAGE_NAME: str = "src.config"
