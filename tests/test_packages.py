"""Unit tests for application metadata and semantic version compatibility."""

from src import AppMetadata, PackageStatus


class TestAppMetadata:
    """Test suite verifying AppMetadata constants, getters, and version compatibility checks."""

    def setup_method(self) -> bool:
        """Initialize test fixture."""
        try:
            self._metadata = AppMetadata()
            return True
        except Exception:
            raise
        finally:
            pass

    def test_app_identity(self) -> None:
        """Verify application name, description, and version strings."""
        try:
            assert self._metadata.m_get_name() == "ResonantAudio"
            assert (
                self._metadata.m_get_description()
                == "Real-Time Modular Microphone Audio Processing Pipeline"
            )
            assert self._metadata.m_get_version() == "0.1.0"
            assert self._metadata.m_get_package_name() == "src"
            assert self._metadata.m_get_status() == PackageStatus.READY
        except Exception:
            raise
        finally:
            pass

    def test_semantic_version_tuple(self) -> None:
        """Verify semantic version tuple structure and component values."""
        try:
            major, minor, patch = self._metadata.m_get_semantic_version()
            assert (major, minor, patch) == (0, 1, 0)
        except Exception:
            raise
        finally:
            pass

    def test_python_compatibility_checker(self) -> None:
        """Verify Python compatibility algorithm across boundary conditions."""
        try:
            assert not self._metadata.m_is_python_compatible(3, 10)  # KD-012: numpy 2.x needs 3.12
            assert not self._metadata.m_is_python_compatible(3, 11)
            assert self._metadata.m_is_python_compatible(3, 12)
            assert self._metadata.m_is_python_compatible(4, 0)

            assert not self._metadata.m_is_python_compatible(3, 9)
            assert not self._metadata.m_is_python_compatible(3, 8)
            assert not self._metadata.m_is_python_compatible(2, 7)
        except Exception:
            raise
        finally:
            pass
