"""Architectural guard verifying ad-hoc log10/FFT/window calls live only in dsp_math."""

import ast
from pathlib import Path

import pytest

from tests.support.math_test_constants import MathTestConstants


class TestNoAdHocMathGuard:
    """Raw dB, decay, FFT, window and filter-design formulas are allowed only in dsp_math."""

    @staticmethod
    def c_DottedName(target: ast.expr) -> str:
        """Return the dotted name a call is made through, such as np.fft.rfft."""
        try:
            parts: list[str] = []
            while isinstance(target, ast.Attribute):
                parts.append(target.attr)
                target = target.value
            if isinstance(target, ast.Name):
                parts.append(target.id)
            return ".".join(reversed(parts))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_StartsWithMinus(node: ast.expr) -> bool:
        """Return True for -t, -t / tau and other products that begin with a minus sign."""
        try:
            while isinstance(node, ast.BinOp):
                node = node.left
            return isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Offenses(cls, source: str) -> list[str]:
        """Collect the banned calls and formulas of one Python source text."""
        try:
            found: list[str] = []
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Call):
                    name = cls.c_DottedName(node.func)
                    if name in MathTestConstants.FORBIDDEN_CALLS:
                        found.append(name)
                    elif (
                        name in MathTestConstants.EXPONENTIAL_CALLS
                        and node.args
                        and cls.c_StartsWithMinus(node.args[0])
                    ):
                        found.append(f"{name}(-t)")
                elif (
                    isinstance(node, ast.BinOp)
                    and isinstance(node.op, ast.Pow)
                    and isinstance(node.left, ast.Constant)
                    and node.left.value == MathTestConstants.DECIBEL_BASE
                ):
                    found.append("10 ** x")
            return found
        except Exception:
            raise
        finally:
            pass

    def test_no_forbidden_calls_outside_dsp_math(self) -> None:
        """Verify every source folder but dsp_math is free of banned raw math."""
        try:
            repo = Path(__file__).resolve().parents[2]
            library = repo / MathTestConstants.LIBRARY_DIR
            assert library.is_dir(), f"library folder is gone: {library}"
            sources = [
                path
                for root in MathTestConstants.GUARDED_ROOTS
                for path in sorted((repo / root).rglob("*.py"))
                if library not in path.parents
            ]
            assert sources, "no guarded sources found"
            offenders = [
                f"{path.relative_to(repo)}:{name}"
                for path in sources
                for name in self.c_Offenses(path.read_text(encoding="utf-8"))
            ]
            assert offenders == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("source", "expected"),
        [
            ("np.fft.rfftfreq(8)", ["np.fft.rfftfreq"]),
            ("firwin(8, 0.5)", ["firwin"]),
            ("signal.ellip(4, 1, 40, 0.5)", ["signal.ellip"]),
            ("gain = 10 ** (level / 20)", ["10 ** x"]),
            ("gain = 10.0 ** level", ["10 ** x"]),
            ("alpha = math.exp(-step / tau)", ["math.exp(-t)"]),
            ("alpha = np.exp(-3.0 * step / tau)", ["np.exp(-t)"]),
            ("mean = math.exp(float(np.mean(band)))", []),
        ],
    )
    def test_guard_sees_the_banned_formulas(self, source: str, expected: list[str]) -> None:
        """Each banned form is reported; a plain exponential is not."""
        try:
            assert self.c_Offenses(source) == expected
        except Exception:
            raise
        finally:
            pass
