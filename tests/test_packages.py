"""Unit tests for application metadata."""

from src import AppMetadata, PackageStatus


class TestAppMetadata:
    """Test suite verifying AppMetadata constants and its package descriptor."""

    def test_app_identity(self) -> None:
        """Verify application name, description, and version strings."""
        try:
            metadata = AppMetadata()
            assert AppMetadata.NAME == "Simply Voice"
            assert (
                AppMetadata.DESCRIPTION == "Real-Time Modular Microphone Audio Processing Pipeline"
            )
            assert metadata.m_get_version() == "0.1.0"
            assert metadata.m_get_package_name() == "src"
            assert metadata.m_get_status() == PackageStatus.READY
        except Exception:
            raise
        finally:
            pass

    def test_lowest_python_version(self) -> None:
        """KD-012: numpy 2.x needs Python 3.12."""
        try:
            assert (AppMetadata.MIN_PYTHON_MAJOR, AppMetadata.MIN_PYTHON_MINOR) == (3, 12)
        except Exception:
            raise
        finally:
            pass
