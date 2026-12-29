"""Guards the single-source-of-truth rule for shared DSP scalar constants (refactor stage S1)."""

import ast
from pathlib import Path

from src.dsp_math import DspConstants
from tests.support.constants_guard_config import ConstantsGuardConfig


class TestDspConstantsUnique:
    """In the src/dsp_* libraries only its owner class may define a reserved scalar constant."""

    @classmethod
    def c_DefinedNames(cls, path: Path) -> list[str]:
        """Return class-level annotated assignment names in a source file."""
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            found: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for stmt in node.body:
                        if isinstance(stmt, ast.AnnAssign) and isinstance(
                            stmt.target, ast.Name
                        ):
                            found.append(stmt.target.id)
            return found
        except Exception:
            raise
        finally:
            pass

    def test_values_are_canonical(self) -> None:
        """Verify canonical scalar constant values match DspConstants."""
        try:
            assert DspConstants.UNITY == ConstantsGuardConfig.UNITY_VALUE
            assert DspConstants.DB_AMP_FACTOR == ConstantsGuardConfig.DB_AMP
            assert DspConstants.DB_POWER_FACTOR == ConstantsGuardConfig.DB_POW
        except Exception:
            raise
        finally:
            pass

    def test_no_redefinition_outside_owner(self) -> None:
        """Ensure reserved scalar constants are only defined in their canonical owner file."""
        try:
            source = Path(__file__).resolve().parents[2] / "src"
            owners = ConstantsGuardConfig.RESERVED_OWNERS
            for name, owner in owners.items():
                if name != "ZERO_FLOAT":  # a forbidden second spelling of ZERO
                    assert name in self.c_DefinedNames(source / owner), name
            scan_dirs = sorted(source.glob(ConstantsGuardConfig.SCAN_PATTERN))
            assert source / "dsp_core" in scan_dirs and source / "dsp_nodes" in scan_dirs
            offenders: list[str] = []
            for scan_dir in scan_dirs:
                paths = sorted(scan_dir.rglob("*.py"))
                assert paths, scan_dir.name
                for path in paths:
                    offenders += [
                        f"{path.relative_to(source).as_posix()}:{name}"
                        for name in self.c_DefinedNames(path)
                        if name in owners and path != source / owners[name]
                    ]
            assert offenders == []
        except Exception:
            raise
        finally:
            pass
