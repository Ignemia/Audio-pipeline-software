"""Unit tests validating pyproject.toml configuration and toolchain setup."""

import unittest
from pathlib import Path

import tomllib

from src import AppMetadata


class ToolchainConstants:
    """Encapsulated constants for pyproject.toml verification."""

    FILENAME: str = "pyproject.toml"
    REQUIRED_TABLES: tuple[str, ...] = (
        "project",
        "tool.pytest.ini_options",
        "tool.ruff",
        "tool.ruff.lint",
        "tool.black",
        "tool.mypy",
    )
    EXPECTED_PYTHON_REQ: str = f">={AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}"
    EXPECTED_PROJECT_NAME: str = "resonant-audio"
    EXPECTED_LINE_LENGTH: int = 100


class TestToolchainConfiguration(unittest.TestCase):
    """Test suite verifying pyproject.toml parsing, tables, and toolchain constraints."""

    def setUp(self) -> None:
        """Locate and load pyproject.toml."""
        self._project_root = Path(__file__).resolve().parent.parent
        self._config_path = self._project_root / ToolchainConstants.FILENAME
        self.assertTrue(
            self._config_path.exists(),
            f"Configuration file {ToolchainConstants.FILENAME} not found at {self._project_root}",
        )
        with open(self._config_path, "rb") as f:
            self._parsed = tomllib.load(f)

    def test_pyproject_toml_exists(self) -> None:
        """Verify that pyproject.toml exists and is a readable file."""
        self.assertTrue(self._config_path.is_file())

    def test_pyproject_contains_required_tool_tables(self) -> None:
        """Verify that all required tool tables exist in parsed TOML."""
        # 1. Project table
        self.assertIn("project", self._parsed)
        project = self._parsed["project"]
        self.assertEqual(project["name"], ToolchainConstants.EXPECTED_PROJECT_NAME)
        self.assertEqual(project["version"], AppMetadata.VERSION)
        self.assertEqual(project["requires-python"], ToolchainConstants.EXPECTED_PYTHON_REQ)

        # 2. Tool table
        self.assertIn("tool", self._parsed)
        tool = self._parsed["tool"]

        # 3. pytest
        self.assertIn("pytest", tool)
        self.assertIn("ini_options", tool["pytest"])
        self.assertEqual(tool["pytest"]["ini_options"]["testpaths"], ["tests"])

        # 4. ruff
        self.assertIn("ruff", tool)
        self.assertEqual(tool["ruff"]["line-length"], ToolchainConstants.EXPECTED_LINE_LENGTH)
        self.assertIn("lint", tool["ruff"])
        self.assertIn("select", tool["ruff"]["lint"])

        # 5. black
        self.assertIn("black", tool)
        self.assertEqual(tool["black"]["line-length"], ToolchainConstants.EXPECTED_LINE_LENGTH)

        # 6. mypy
        self.assertIn("mypy", tool)
        self.assertTrue(tool["mypy"]["strict"])
        self.assertEqual(
            tool["mypy"]["python_version"],
            f"{AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}",
        )

    def test_python_requirement_matches_app_metadata(self) -> None:
        """Verify the Python requirement in pyproject.toml matches AppMetadata minimums."""
        req_string = self._parsed["project"]["requires-python"]
        expected = f">={AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}"
        self.assertEqual(req_string, expected)


if __name__ == "__main__":
    unittest.main()
