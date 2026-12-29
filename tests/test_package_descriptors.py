"""Smoke tests verifying all subsystem package descriptors conform to PackageInfoBase."""

import unittest

from installer import InstallerPackageInfo
from src import AppMetadata, PackageInfoBase, PackageStatus
from src.api import ApiPackageInfo
from src.app import AppPackageInfo
from src.audio import AudioPackageInfo
from src.config import ConfigPackageInfo
from src.diagnostics import DiagnosticsPackageInfo
from src.dsp_graph import DspPackageInfo
from src.hardware import HardwarePackageInfo
from src.mcp import McpPackageInfo
from src.scripting import ScriptingPackageInfo
from src.visualizer import VisualizerPackageInfo
from tests import TestsPackageInfo


class TestPackageDescriptors(unittest.TestCase):
    """Test suite verifying all subsystem package descriptors implement PackageInfoBase."""

    def test_all_descriptors_conform_to_contract(self) -> None:
        """Verify each package descriptor returns correct package name, version, and status."""
        try:
            placeholders: set[str] = {"installer", "src.hardware", "src.mcp", "src.scripting"}
            descriptors: list[tuple[PackageInfoBase, str]] = [
                (ApiPackageInfo(), "src.api"),
                (AppPackageInfo(), "src.app"),
                (AudioPackageInfo(), "src.audio"),
                (DspPackageInfo(), "src.dsp_graph"),
                (VisualizerPackageInfo(), "src.visualizer"),
                (DiagnosticsPackageInfo(), "src.diagnostics"),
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
                status = PackageStatus.READY
                if expected_pkg_name in placeholders:
                    status = PackageStatus.INITIALIZING
                self.assertEqual(desc.m_get_status(), status)
        except Exception:
            raise
        finally:
            pass
