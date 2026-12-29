"""The commit hook runs with the Python it finds itself, also outside an activated .venv."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestCommitHook:
    """Debian and macOS have only python3; on Windows "python" may be the Store placeholder."""

    def test_no_npm_script_of_the_hook_needs_python_on_path(self) -> None:
        """npm starts what stands in package.json, and there it can only be the bare word."""
        try:
            hook = (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
            names = re.findall(r"^\s*npm --prefix frontend (?:run )?(\S+)$", hook, re.MULTILINE)
            assert names
            for folder in ("", "webapp", "docs-deck"):
                package = ROOT / "frontend" / folder / "package.json"
                scripts = json.loads(package.read_text(encoding="utf-8"))["scripts"]
                bare = [name for name in names if re.search(r"\bpython\b", scripts.get(name, ""))]
                assert bare == [], package
        except Exception:
            raise
        finally:
            pass
