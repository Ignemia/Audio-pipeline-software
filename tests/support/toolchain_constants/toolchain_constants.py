"""Encapsulated constants for pyproject.toml verification."""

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
