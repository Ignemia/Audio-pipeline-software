"""Unit and smoke tests for package structure, metadata, and subsystem imports."""

import unittest

from installer import InstallerPackageInfo
from src import AppMetadata, PackageInfoBase, PackageStatus
from src.api import ApiPackageInfo
from src.app import AppPackageInfo
from src.audio import AudioPackageInfo
from src.config import ConfigPackageInfo
from src.dsp_graph import DspPackageInfo
from src.hardware import HardwarePackageInfo
from src.mcp import McpPackageInfo
from src.scripting import ScriptingPackageInfo
from src.visualizer import VisualizerPackageInfo
from tests import TestsPackageInfo


class TestAppMetadata(unittest.TestCase):
    """Test suite verifying AppMetadata constants, getters, and version compatibility checks."""

    def setUp(self) -> None:
        """Initialize test fixture."""
        self._metadata = AppMetadata()

    def test_app_identity(self) -> None:
        """Verify application name, description, and version strings."""
        self.assertEqual(self._metadata.m_get_name(), "ResonantAudio")
        self.assertEqual(
            self._metadata.m_get_description(),
            "Real-Time Modular Microphone Audio Processing Pipeline",
        )
        self.assertEqual(self._metadata.m_get_version(), "0.1.0")
        self.assertEqual(self._metadata.m_get_package_name(), "src")
        self.assertEqual(self._metadata.m_get_status(), PackageStatus.READY)

    def test_semantic_version_tuple(self) -> None:
        """Verify semantic version tuple structure and component values."""
        major, minor, patch = self._metadata.m_get_semantic_version()
        self.assertEqual((major, minor, patch), (0, 1, 0))

    def test_python_compatibility_checker(self) -> None:
        """Verify Python compatibility algorithm across boundary conditions."""
        # Supported versions: >= 3.10
        self.assertTrue(self._metadata.m_is_python_compatible(3, 10))
        self.assertTrue(self._metadata.m_is_python_compatible(3, 11))
        self.assertTrue(self._metadata.m_is_python_compatible(3, 12))
        self.assertTrue(self._metadata.m_is_python_compatible(4, 0))

        # Unsupported versions: < 3.10
        self.assertFalse(self._metadata.m_is_python_compatible(3, 9))
        self.assertFalse(self._metadata.m_is_python_compatible(3, 8))
        self.assertFalse(self._metadata.m_is_python_compatible(2, 7))


class TestPackageDescriptors(unittest.TestCase):
    """Test suite verifying all subsystem package descriptors implement PackageInfoBase."""

    def test_all_descriptors_conform_to_contract(self) -> None:
        """Verify each package descriptor returns correct package name, version, and status."""
        descriptors: list[tuple[PackageInfoBase, str]] = [
            (ApiPackageInfo(), "src.api"),
            (AppPackageInfo(), "src.app"),
            (AudioPackageInfo(), "src.audio"),
            (DspPackageInfo(), "src.dsp_graph"),
            (VisualizerPackageInfo(), "src.visualizer"),
            (HardwarePackageInfo(), "src.hardware"),
            (ScriptingPackageInfo(), "src.scripting"),
            (McpPackageInfo(), "src.mcp"),
            (ConfigPackageInfo(), "src.config"),
            (InstallerPackageInfo(), "installer"),
            (TestsPackageInfo(), "tests"),
        ]

        for desc, expected_pkg_name in descriptors:
            self.assertIsInstance(desc, PackageInfoBase)
            self.assertEqual(desc.m_get_package_name(), expected_pkg_name)
            self.assertEqual(desc.m_get_version(), AppMetadata.VERSION)
            self.assertEqual(desc.m_get_status(), PackageStatus.READY)


if __name__ == "__main__":
    unittest.main()
