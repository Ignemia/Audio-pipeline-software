"""Diagnostics (runtime log and debug probes) package metadata descriptor."""

from src import PackageInfoBase


class DiagnosticsPackageInfo(PackageInfoBase):
    """Identity descriptor for the diagnostics package."""

    PACKAGE_NAME: str = "src.diagnostics"
