"""Application-level metadata."""

from src.package_info_base import PackageInfoBase
from src.version_constants import VersionConstants


class AppMetadata(PackageInfoBase):
    """Name, version, description and lowest Python version of the application."""

    PACKAGE_NAME: str = "src"
    NAME: str = "Simply Voice"
    VERSION: str = VersionConstants.VERSION
    DESCRIPTION: str = "Real-Time Modular Microphone Audio Processing Pipeline"
    MIN_PYTHON_MAJOR: int = 3
    MIN_PYTHON_MINOR: int = 12
