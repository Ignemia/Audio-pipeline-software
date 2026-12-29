"""A small checkout with stand-ins for Node.js, npm and Vite; nothing is downloaded."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# "npm ci" makes the packages; "node vite.js build" copies the page and notes that it ran.
# Files in the checkout steer both: node-version, build-fails, build-pause.
STAND_IN = """
import pathlib, sys, time
tool, *words = sys.argv[1:]
root = pathlib.Path(__file__).resolve().parent
log = root / "commands.log"
def steer(name, default=""):
    file = root / name
    return file.read_text(encoding="utf-8") if file.is_file() else default
if words == ["--version"]:
    print("v" + steer("node-version", "24.1.0"))
    sys.exit(0)
with log.open("a", encoding="utf-8") as note:
    note.write(f"{tool} {words[0] if tool == 'npm' else pathlib.Path.cwd().name}\\n")
if tool == "npm":
    if steer("npm-fails"):
        sys.exit("npm: no network")
    vite = root / "frontend" / "node_modules" / "vite" / "bin" / "vite.js"
    vite.parent.mkdir(parents=True, exist_ok=True)
    vite.write_text("", encoding="utf-8")
    sys.exit(0)
time.sleep(float(steer("build-pause", "0")))
if steer("build-fails"):
    print("vite: a component is broken")
    sys.exit(1)
out = pathlib.Path(words[words.index("--outDir") + 1])
(out / "assets").mkdir(parents=True)
page = pathlib.Path("src", "page.ts").read_text(encoding="utf-8")
(out / "assets" / f"page-{len(page)}.js").write_text(page, encoding="utf-8")
pages = ("index.html", "review.html") if pathlib.Path.cwd().name == "webapp" else ("index.html",)
for name in (*pages, *steer("extra-page").split()):
    (out / name).write_text(page, encoding="utf-8")
"""

# Stands in for tools/docs_extractor.
EXTRACTOR = """
import pathlib, sys
assert sys.argv[1:] == ["--bundles"]
data = pathlib.Path(__file__).resolve().parents[2] / "docs" / "deck_data"
(data / "uml.bundle.json").write_text("{}", encoding="utf-8")
"""


class FrontendCheckout:
    """Runs the real builder on it."""

    PAGE: str = "frontend/webapp/src/page.ts"
    DECK_PAGE: str = "frontend/docs-deck/src/page.ts"
    LOCK_FILE: str = "frontend/package-lock.json"
    BUILT_PAGE: str = "frontend/webapp/dist/index.html"
    BUILT_DECK: str = "docs/plans/index.html"
    BUILD_TIMEOUT_S: float = 60.0

    def __init__(self, root: Path) -> None:
        """Write the sources and the stand-ins into root."""
        try:
            self.m_root: Path = root
            self.m_tools: Path = root / "tools-on-path"
            sources = {
                "frontend/package.json": "{}\n",
                self.LOCK_FILE: "{}\n",
                "frontend/tsconfig.base.json": "{}\n",
                "frontend/shared/src/index.ts": "shared\n",
                "frontend/webapp/package.json": json.dumps({"engines": {"node": ">=22.18.0"}}),
                self.PAGE: "first\n",
                self.DECK_PAGE: "first deck\n",
                "docs/deck_data/phases.json": "[]\n",
                "docs/plans/m01_plan.md": "written by hand\n",
                "tools/docs_extractor/__init__.py": EXTRACTOR,
                "stand_in.py": STAND_IN,
            }
            for name, text in sources.items():
                self.m_write(name, text)
            self.m_tools.mkdir()
            for tool in ("node", "npm"):
                self.__m_add_tool(tool)
        except Exception as exc:
            raise RuntimeError(f"No test checkout: {exc}") from exc
        finally:
            pass

    def __m_add_tool(self, tool: str) -> bool:
        """Put a program of this name on the PATH of the builder."""
        try:
            command = f'"{sys.executable}" "{self.m_root / "stand_in.py"}" {tool}'
            if sys.platform == "win32":
                self.m_write(f"{self.m_tools.name}/{tool}.cmd", f"@{command} %*\r\n")
                return True
            self.m_write(f"{self.m_tools.name}/{tool}", f'#!/bin/sh\nexec {command} "$@"\n')
            (self.m_tools / tool).chmod(0o755)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_write(self, name: str, text: str) -> Path:
        """Write one file of the checkout as it is, with these line endings."""
        try:
            path = self.m_root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="")
            return path
        except Exception:
            raise
        finally:
            pass

    def m_read(self, name: str) -> str:
        """One file of the checkout; nothing when it is not there."""
        try:
            path = self.m_root / name
            return path.read_text(encoding="utf-8") if path.is_file() else ""
        except Exception:
            raise
        finally:
            pass

    def m_start(self, *targets: str) -> subprocess.Popen[str]:
        """Start the builder; only the stand-ins are on its PATH."""
        try:
            code = (
                "import pathlib, sys; from tools.frontend_builder import FrontendBuilderCli; "
                "sys.exit(FrontendBuilderCli.s_Main(sys.argv[2:], pathlib.Path(sys.argv[1])))"
            )
            return subprocess.Popen(
                [sys.executable, "-c", code, str(self.m_root), *targets],
                cwd=ROOT,
                env={**os.environ, "PATH": str(self.m_tools)},
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            raise
        finally:
            pass

    def m_build(self, *targets: str) -> tuple[int, str]:
        """Run the builder to its end: exit code and what it said.

        A builder that does not end is killed, so that it lets go of the temporary folder.
        """
        try:
            builder = self.m_start(*targets)
            try:
                output, _ = builder.communicate(timeout=self.BUILD_TIMEOUT_S)
            except subprocess.TimeoutExpired as expired:
                builder.kill()
                output, _ = builder.communicate(timeout=self.BUILD_TIMEOUT_S)
                raise RuntimeError(f"The builder did not end; it said:\n{output}") from expired
            return builder.returncode, output
        except Exception:
            raise
        finally:
            pass

    def m_take_commands(self) -> list[str]:
        """What the stand-ins were asked for since the last call."""
        log = self.m_root / "commands.log"
        try:
            return log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
        except Exception:
            raise
        finally:
            log.unlink(missing_ok=True)
