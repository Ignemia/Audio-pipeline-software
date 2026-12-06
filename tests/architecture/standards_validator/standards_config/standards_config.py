"""Central configuration for Python and frontend coding standards."""

from pathlib import Path


class StandardsConfig:
    """Authoritative limits, naming patterns, and enforcement roots."""

    HARD_PY_LINES: int = 500
    SOFT_PY_LINES: int = 250
    HARD_FRONTEND_CODE_LINES: int = 500
    SOFT_FRONTEND_CODE_LINES: int = 250
    HARD_STYLUS_LINES: int = 750
    SOFT_STYLUS_LINES: int = 300

    SUPPORTING_FILENAMES: frozenset[str] = frozenset(
        {
            "utils.py",
            "api.py",
            "connector.py",
            "dsp.py",
            "constants.py",
        }
    )

    EXEMPT_STDLIB_OVERRIDES: frozenset[str] = frozenset(
        {
            "do_GET",
            "do_POST",
            "do_PUT",
            "do_DELETE",
            "do_OPTIONS",
            "log_message",
            "format_message",
            "run",
            "exit",
            "error",
        }
    )

    ALLOWED_JS_RUNTIME_DEPS: frozenset[str] = frozenset(
        {
            "vue",
            "lodash",
            "lodash-es",
            "three",
            "axios",
        }
    )

    STRICT_PYTHON_ROOTS: tuple[str, ...] = (
        "tests/architecture/standards_validator",
        "src/package_info_base",
        "src/app_metadata",
        "src/dsp_core",
        "src/dsp_math",
        "src/dsp_output_controls",
        "src/dsp_graph",
        "src/dsp_cli",
        "src/dsp_nodes/__init__.py",
        "src/dsp_nodes/catalog_entry",
        "src/dsp_nodes/class_node_factory",
        "src/dsp_nodes/default_node_catalog",
        "src/dsp_nodes/io_common",
        "src/dsp_nodes/mic_input",
        "src/dsp_nodes/virtual_output",
        "src/dsp_nodes/passthrough",
        "src/dsp_nodes/limiter",
        "src/dsp_nodes/gate",
        "src/dsp_nodes/compressor",
    )

    @staticmethod
    def s_GetRepoRoot() -> Path:
        """Return repository root directory."""
        result: Path = Path(__file__).resolve()
        try:
            for parent in result.parents:
                if (parent / "pyproject.toml").is_file():
                    return parent
            return result.parents[4]
        except OSError:
            return Path.cwd()
        finally:
            pass

    @staticmethod
    def s_GetStrictPythonRoots() -> tuple[str, ...]:
        """Return relative directories strictly enforced by CI standards gate."""
        result: tuple[str, ...] = ()
        try:
            result = StandardsConfig.STRICT_PYTHON_ROOTS
            return result
        except AttributeError:
            return ()
        finally:
            pass

    @staticmethod
    def s_GetAllowedSupportingFiles() -> frozenset[str]:
        """Return filenames allowed as class-scoped supporting files."""
        result: frozenset[str] = frozenset()
        try:
            result = StandardsConfig.SUPPORTING_FILENAMES
            return result
        except AttributeError:
            return frozenset()
        finally:
            pass

    @staticmethod
    def s_GetAllowedJsDeps() -> frozenset[str]:
        """Return allowed runtime npm dependency names."""
        result: frozenset[str] = frozenset()
        try:
            result = StandardsConfig.ALLOWED_JS_RUNTIME_DEPS
            return result
        except AttributeError:
            return frozenset()
        finally:
            pass
