"""Evaluates the webapp's TypeScript modules with Node, so a test compares their real values."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, NoReturn

import pytest

WEBAPP = Path(__file__).resolve().parents[3] / "frontend" / "webapp"
NODE_TIMEOUT_S = 120
# Set by the CI job that has Node and the webapp packages: there a missing one is a failure.
REQUIRE_VARIABLE = "RA_REQUIRE_WEBAPP_TESTS"
# Node needs the file endings that Vite adds by itself.
ADD_FILE_ENDINGS = """
import { registerHooks } from 'node:module';
registerHooks({ resolve(specifier, context, next) {
  const bare = specifier.startsWith('.') && !/[.][a-z]+$/.test(specifier);
  return next(bare ? `${specifier}.ts` : specifier, context);
} });
"""
CAN_READ_TYPESCRIPT = (
    "process.exit(process.features.typescript && require('node:module').registerHooks ? 0 : 1)"
)


class WebappModuleRunner:
    """Runs a script inside frontend/webapp and returns the JSON it prints."""

    @staticmethod
    def s_Unavailable(reason: str) -> NoReturn:
        """Skip the test, or fail it where the webapp tests have to run."""
        try:
            if os.environ.get(REQUIRE_VARIABLE):
                pytest.fail(f"{reason}; {REQUIRE_VARIABLE} is set")
            pytest.skip(reason)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Evaluate(script: str, preload: str = "") -> Any:
        """Run an ES module script; see s_Unavailable for a Node that cannot read TypeScript.

        preload is a module path, relative to frontend/webapp, that Node imports first; it must
        then add the file endings itself, as tests/appHarness.ts does.
        """
        try:
            node = shutil.which("node")
            if node is None or (
                subprocess.run(
                    [node, "-e", CAN_READ_TYPESCRIPT], timeout=NODE_TIMEOUT_S, check=False
                ).returncode
            ):
                WebappModuleRunner.s_Unavailable(
                    "needs a Node.js that runs TypeScript files (22.18 or newer)"
                )
            options = ["--import", preload] if preload else []
            if not preload:
                script = ADD_FILE_ENDINGS + script
            done = subprocess.run(
                [node, *options, "--input-type=module", "-e", script],
                cwd=WEBAPP,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=NODE_TIMEOUT_S,
                check=False,
            )
            assert done.returncode == 0, done.stderr
            # A preload that uses node:test adds its own summary after the answer of the script.
            answer, _ = json.JSONDecoder().raw_decode(done.stdout)
            return answer
        except Exception:
            raise
        finally:
            pass
