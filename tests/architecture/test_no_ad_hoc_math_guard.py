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

    @staticmethod
    def c_ImportedNames(tree: ast.Module) -> dict[str, str]:
        """Return the full name behind each name an import binds, such as np: numpy."""
        try:
            imported: dict[str, str] = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.asname:
                            imported[alias.asname] = alias.name
                elif isinstance(node, ast.ImportFrom) and node.module:
                    for alias in node.names:
                        imported[alias.asname or alias.name] = f"{node.module}.{alias.name}"
            return imported
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_ResolvedParts(cls, target: ast.expr, imported: dict[str, str]) -> list[str]:
        """Return the parts of the full name a call is made through."""
        try:
            first, dot, rest = cls.c_DottedName(target).partition(".")
            return f"{imported.get(first, first)}{dot}{rest}".split(".")
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_IsSquare(cls, node: ast.expr, imported: dict[str, str]) -> bool:
        """Return True for x ** 2, x * x and np.square(x)."""
        try:
            if isinstance(node, ast.Call):
                return (
                    cls.c_ResolvedParts(node.func, imported)[-1]
                    == MathTestConstants.SQUARE_NAME
                )
            if not isinstance(node, ast.BinOp):
                return False
            if isinstance(node.op, ast.Pow):
                return isinstance(node.right, ast.Constant) and node.right.value == 2
            return isinstance(node.op, ast.Mult) and ast.dump(node.left) == ast.dump(node.right)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_HoldsMeanSquare(cls, node: ast.expr, imported: dict[str, str]) -> bool:
        """Return True for a mean of squares, or a sum of squares that is divided."""
        try:
            for inner in ast.walk(node):
                if isinstance(inner, ast.Call) and inner.args:
                    name = cls.c_ResolvedParts(inner.func, imported)[-1]
                    if name in MathTestConstants.MEAN_NAMES and cls.c_IsSquare(
                        inner.args[0], imported
                    ):
                        return True
                if not isinstance(inner, ast.BinOp) or not isinstance(inner.op, ast.Div):
                    continue
                for total in ast.walk(inner.left):
                    if not isinstance(total, ast.Call) or not total.args:
                        continue
                    name = cls.c_ResolvedParts(total.func, imported)[-1]
                    if name not in MathTestConstants.SUM_NAMES:
                        continue
                    both = total.args[:2]
                    is_dot = len(both) == 2 and ast.dump(both[0]) == ast.dump(both[1])
                    if is_dot or cls.c_IsSquare(total.args[0], imported):
                        return True
            return False
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_CallOffense(cls, node: ast.Call, imported: dict[str, str]) -> str:
        """Return what one call does that only dsp_math may do, else ''."""
        try:
            written = cls.c_DottedName(node.func)
            parts = cls.c_ResolvedParts(node.func, imported)
            name = parts[-1]
            first = node.args[0] if node.args else None
            if name in MathTestConstants.FORBIDDEN_NAMES or (
                MathTestConstants.FORBIDDEN_MODULES & set(parts[:-1])
            ):
                return written
            if first is None:
                return ""
            if name == MathTestConstants.EXPONENTIAL_NAME and cls.c_StartsWithMinus(first):
                return f"{written}(-t)"
            if (
                name == MathTestConstants.POWER_NAME
                and isinstance(first, ast.Constant)
                and first.value == MathTestConstants.DECIBEL_BASE
            ):
                return "10 ** x"
            if name == MathTestConstants.ROOT_NAME and cls.c_HoldsMeanSquare(first, imported):
                return "RMS"
            return ""
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Offenses(cls, source: str) -> list[str]:
        """Collect the banned calls and formulas of one Python source text."""
        try:
            found: list[str] = []
            tree = ast.parse(source)
            imported = cls.c_ImportedNames(tree)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    offense = cls.c_CallOffense(node, imported)
                    if offense:
                        found.append(offense)
                elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                    if (
                        isinstance(node.left, ast.Constant)
                        and node.left.value == MathTestConstants.DECIBEL_BASE
                    ):
                        found.append("10 ** x")
                    elif (
                        isinstance(node.right, ast.Constant)
                        and node.right.value == MathTestConstants.ROOT_EXPONENT
                        and cls.c_HoldsMeanSquare(node.left, imported)
                    ):
                        found.append("RMS")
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
            ("np.fft.fft(block)", ["np.fft.fft"]),
            ("import scipy.fft\nscipy.fft.dct(block)", ["scipy.fft.dct"]),
            ("from scipy import fft as transform\ntransform.dct(block)", ["transform.dct"]),
            ("from scipy.signal import butter as design\ndesign(4, 0.5)", ["design"]),
            ("np.hamming(8)", ["np.hamming"]),
            ("from scipy.signal import get_window\nget_window('hann', 8)", ["get_window"]),
            ("signal.windows.tukey(8)", ["signal.windows.tukey"]),
            ("from math import log10\nlevel = 20 * log10(peak)", ["log10"]),
            ("gain = np.power(10, level / 20)", ["10 ** x"]),
            ("rms = np.sqrt(np.mean(block**2))", ["RMS"]),
            ("from numpy import mean, sqrt\nrms = sqrt(mean(block * block))", ["RMS"]),
            ("rms = math.sqrt(np.dot(block, block) / block.size)", ["RMS"]),
            ("rms = np.mean(np.square(block)) ** 0.5", ["RMS"]),
            ("length = np.sqrt(np.dot(block, block))", []),
            ("spread = np.sqrt(np.mean(block))", []),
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
