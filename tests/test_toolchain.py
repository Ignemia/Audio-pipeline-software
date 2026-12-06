"""Unit tests validating pyproject.toml configuration and toolchain setup."""

from pathlib import Path

import tomllib

from src import AppMetadata
from tests.support.toolchain_constants import ToolchainConstants


class TestToolchainConfiguration:
    """Test suite verifying pyproject.toml parsing, tables, and toolchain constraints."""

    def setup_method(self) -> bool:
        """Locate and load pyproject.toml."""
        try:
            self._project_root = Path(__file__).resolve().parent.parent
            self._config_path = self._project_root / ToolchainConstants.FILENAME
            assert self._config_path.exists(), (
                f"Configuration file {ToolchainConstants.FILENAME} not found at "
                f"{self._project_root}"
            )
            with open(self._config_path, "rb") as f:
                self._parsed = tomllib.load(f)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_pyproject_toml_exists(self) -> None:
        """Verify that pyproject.toml exists and is a readable file."""
        try:
            assert self._config_path.is_file()
        except Exception:
            raise
        finally:
            pass

    def test_pyproject_contains_required_tool_tables(self) -> None:
        """Verify that all required tool tables exist in parsed TOML."""
        try:
            assert "project" in self._parsed
            project = self._parsed["project"]
            assert project["name"] == ToolchainConstants.EXPECTED_PROJECT_NAME
            assert project["version"] == AppMetadata.VERSION
            assert project["requires-python"] == ToolchainConstants.EXPECTED_PYTHON_REQ

            assert "tool" in self._parsed
            tool = self._parsed["tool"]

            assert "pytest" in tool
            assert "ini_options" in tool["pytest"]
            assert tool["pytest"]["ini_options"]["testpaths"] == ["tests"]

            assert "ruff" in tool
            assert tool["ruff"]["line-length"] == ToolchainConstants.EXPECTED_LINE_LENGTH
            assert "lint" in tool["ruff"]
            assert "select" in tool["ruff"]["lint"]

            assert "black" in tool
            assert tool["black"]["line-length"] == ToolchainConstants.EXPECTED_LINE_LENGTH

            assert "mypy" in tool
            assert tool["mypy"]["strict"] is True
            assert (
                tool["mypy"]["python_version"]
                == f"{AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}"
            )
        except Exception:
            raise
        finally:
            pass

    def test_python_requirement_matches_app_metadata(self) -> None:
        """Verify the Python requirement in pyproject.toml matches AppMetadata minimums."""
        try:
            req_string = self._parsed["project"]["requires-python"]
            expected = f">={AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}"
            assert req_string == expected
        except Exception:
            raise
        finally:
            pass
