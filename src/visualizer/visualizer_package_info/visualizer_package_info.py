"""Visualizer and telemetry package metadata descriptor."""

from src import PackageInfoBase


class VisualizerPackageInfo(PackageInfoBase):
    """Identity descriptor for the visualizer and telemetry package."""

    PACKAGE_NAME: str = "src.visualizer"
