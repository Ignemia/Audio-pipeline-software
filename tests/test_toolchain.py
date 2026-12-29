"""Unit tests validating pyproject.toml configuration and toolchain setup."""

import re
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

    def test_pyproject_contains_required_tool_tables(self) -> None:
        """Verify that all required tool tables exist in parsed TOML."""
        try:
            assert "project" in self._parsed
            project = self._parsed["project"]
            assert project["name"] == ToolchainConstants.EXPECTED_PROJECT_NAME
            assert project["version"] == AppMetadata.VERSION
            assert project["requires-python"] == ToolchainConstants.EXPECTED_PYTHON_REQ
            assert "dependencies" not in project, "the package lists live in requirements*.txt"

            assert "tool" in self._parsed
            tool = self._parsed["tool"]

            assert "pytest" in tool
            assert "ini_options" in tool["pytest"]
            assert tool["pytest"]["ini_options"]["testpaths"] == ["tests"]

            assert "ruff" in tool
            assert tool["ruff"]["line-length"] == ToolchainConstants.EXPECTED_LINE_LENGTH
            assert "lint" in tool["ruff"]
            assert "select" in tool["ruff"]["lint"]

            assert "pyrefly" in tool
            assert tool["pyrefly"]["min-severity"] == "warn"
            assert tool["pyrefly"]["enabled-ignores"] == ["pyre"]
            assert (
                tool["pyrefly"]["python-version"]
                == f"{AppMetadata.MIN_PYTHON_MAJOR}.{AppMetadata.MIN_PYTHON_MINOR}"
            )
        except Exception:
            raise
        finally:
            pass

    def test_ruff_leaves_the_naming_rules_off(self) -> None:
        """pep8-naming (N) conflicts with the Hungarian notation and stays unselected."""
        try:
            ruff = self._parsed["tool"]["ruff"]
            tables = (ruff, ruff["lint"])
            keys = ("select", "extend-select")
            selected = [rule for table in tables for key in keys for rule in table.get(key, [])]
            assert selected
            assert not [rule for rule in selected if re.fullmatch(r"ALL|N\d*", rule)]
        except Exception:
            raise
        finally:
            pass

    def test_gate_tools_have_exact_versions(self) -> None:
        """A new release must not change the "0 errors" gate without a commit."""
        try:
            tools = (self._project_root / "requirements-dev.txt").read_text("utf-8")
            for name in ("ruff", "pyrefly", "scipy-stubs"):
                assert re.search(rf"(?m)^{name}==[\d.]+$", tools), name
            shared = (self._project_root / "requirements-ci.txt").read_text("utf-8").split("\n")
            packages = [line for line in shared if line and not line.startswith("#")]
            assert packages == ["-r requirements.txt", "-r requirements-dev.txt"]
        except Exception:
            raise
        finally:
            pass

    def test_setup_scripts_support_the_required_ci_versions(self) -> None:
        """Both setup scripts accept exactly the Python versions that CI requires."""
        try:
            workflow = (self._project_root / ".github/workflows/tests.yml").read_text("utf-8")
            tested = re.search(r"(?m)^ +python: \[(.+)\]$", workflow)
            optional = re.search(r"(?m)^ +continue-on-error: (.+)$", workflow)
            assert tested and optional, "the CI matrix has another form than this test reads"
            required = {int(minor) for minor in re.findall(r'"3\.(\d+)"', tested.group(1))}
            required -= {int(minor) for minor in re.findall(r"'3\.(\d+)'", optional.group(1))}
            assert required
            span = f"3.{min(required)}-3.{max(required)}"
            lists = {
                "setup.ps1": r"\$SupportedMinors = @\(([\d, ]+)\)",
                "setup.sh": r'SUPPORTED_MINORS="([\d ]+)"',
            }
            for script, pattern in lists.items():
                text = (self._project_root / script).read_text("utf-8")
                found = re.search(pattern, text)
                assert found, f"{script} has no list of supported versions"
                assert {int(minor) for minor in re.findall(r"\d+", found.group(1))} == required
                assert set(re.findall(r"3\.\d+-3\.\d+", text)) <= {span}, script
        except Exception:
            raise
        finally:
            pass
