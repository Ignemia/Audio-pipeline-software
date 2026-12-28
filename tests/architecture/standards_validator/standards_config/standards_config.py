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
            "conftest.py",
        }
    )

    EXEMPT_STDLIB_OVERRIDES: frozenset[str] = frozenset(
        {
            "do_GET",
            "do_POST",
            "do_PUT",
            "do_DELETE",
            "do_HEAD",
            "do_OPTIONS",
            "handle_one_request",
            "setup",
            "readinto",
            "log_message",
            "format_message",
            "run",
            "exit",
            "error",
            "setUp",
            "tearDown",
            "setup_method",
            "teardown_method",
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

    # Build and type-check tools; a library the pages run belongs in the list above.
    ALLOWED_JS_DEV_DEPS: frozenset[str] = frozenset(
        {
            "@types/lodash-es",
            "@vitejs/plugin-vue",
            "stylus",
            "typescript",
            "vite",
            "vue-tsc",
        }
    )

    # Import paths of the workspace itself (path alias and workspace package).
    LOCAL_JS_IMPORTS: tuple[str, ...] = ("@shared/", "@simply-voice/shared")

    STRICT_PYTHON_ROOTS: tuple[str, ...] = (
        "tests/architecture/standards_validator",
        "src/package_info_base",
        "src/app_metadata",
        "src/dsp_core",
        "src/common",
        "src/win32",
        "src/dsp_math",
        "src/dsp_output_controls",
        "src/dsp_inference",
        "src/dsp_graph",
        "src/dsp_cli",
        "src/dsp_nodes",
        "src/hardware",
        "src/mcp",
        "src/scripting",
        "src/visualizer",
        "src/diagnostics",
        "src/config",
        "src/audio",
        "src/api",
        "src/app",
        "main.py",
        "installer",
        "tools",
        "tests",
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
