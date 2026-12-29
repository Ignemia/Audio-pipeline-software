"""Central configuration for Python and frontend coding standards."""

import ast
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

    # Only these files, and tests, may hold functions outside a class (main.py: the entry point).
    LOOSE_FUNCTION_FILES: frozenset[str] = frozenset({"utils.py", "dsp.py", "main.py"})
    TEST_ROOT: str = "tests/"

    # Names a class must take over from a library base; no other class may use them.
    LIBRARY_NAMES: dict[str, frozenset[str]] = {
        "BaseHTTPRequestHandler": frozenset(
            {
                "do_GET",
                "do_POST",
                "do_PUT",
                "do_DELETE",
                "do_HEAD",
                "do_OPTIONS",
                "handle_one_request",
                "setup",
                "log_message",
                "send_response",
                "headers",
                "rfile",
                "close_connection",
            }
        ),
        "SocketIO": frozenset({"readinto"}),
    }
    # A local or loop variable of one or two letters is opaque, apart from these. The maths
    # library may use the symbols of its formulas.
    SHORT_NAME_LENGTH: int = 2
    SHORT_NAMES_ALLOWED: frozenset[str] = frozenset({"_", "ok", "i", "x", "y"})
    MATH_SYMBOL_ROOT: str = "src/dsp_math/"

    # A pytest class has no base: pytest finds these by the name of the class.
    PYTEST_CLASS_PREFIX: str = "Test"
    PYTEST_NAMES: frozenset[str] = frozenset({"setup_method"})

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
            "@types/node",  # types only: the frontend tests run under Node.js
            "@vitejs/plugin-vue",
            "stylus",
            "typescript",
            "vite",
            "vue-tsc",
        }
    )

    # Import paths of the workspace itself (path alias and workspace package).
    LOCAL_JS_IMPORTS: tuple[str, ...] = ("@shared/", "@simply-voice/shared")

    # CSS blocks of their own although their name begins with the name of another block.
    SEPARATE_CSS_BLOCKS: frozenset[str] = frozenset(
        {"ra-modcanvas-node", "ra-modcanvas-uml", "ra-plan-chip-row"}
    )

    STRICT_PYTHON_ROOTS: tuple[str, ...] = (
        "src",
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
    def s_GetLibraryNames(class_node: ast.ClassDef) -> frozenset[str]:
        """Return the names a class may use because its library base (or pytest) asks for them."""
        names: frozenset[str] = frozenset()
        try:
            for base in class_node.bases:
                base_name = ast.unparse(base).rsplit(".", 1)[-1]
                names |= StandardsConfig.LIBRARY_NAMES.get(base_name, frozenset())
            if class_node.name.startswith(StandardsConfig.PYTEST_CLASS_PREFIX):
                names |= StandardsConfig.PYTEST_NAMES
            return names
        except Exception:
            raise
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
