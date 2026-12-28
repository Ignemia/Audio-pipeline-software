"""Architectural guard verifying ad-hoc log10/FFT/window calls live only in dsp_math."""

import ast
from pathlib import Path

from tests.support.math_test_constants import MathTestConstants


class TestNoAdHocMathGuard:
    """Raw log10, FFT, window and filter-design calls are allowed only inside dsp_math."""

    @staticmethod
    def c_CallNames(path: Path) -> list[str]:
        """Collect dotted call-site function names from Python source file."""
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            names: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    parts: list[str] = []
                    target = node.func
                    while isinstance(target, ast.Attribute):
                        parts.append(target.attr)
                        target = target.value
                    if isinstance(target, ast.Name):
                        parts.append(target.id)
                    names.append(".".join(reversed(parts)))
            return names
        except Exception:
            raise
        finally:
            pass

    def test_no_forbidden_calls_outside_dsp_math(self) -> None:
        """Verify guarded source layers contain zero banned raw math calls."""
        try:
            repo = Path(__file__).resolve().parents[2]
            offenders: list[str] = []
            for rel in MathTestConstants.GUARDED_DIRS:
                sources = sorted((repo / rel).rglob("*.py"))
                assert sources, f"guarded folder is gone or empty: {rel}"
                for path in sources:
                    for name in self.c_CallNames(path):
                        if name in MathTestConstants.FORBIDDEN_CALLS:
                            offenders.append(f"{path.relative_to(repo)}:{name}")
            assert offenders == []
        except Exception:
            raise
        finally:
            pass
