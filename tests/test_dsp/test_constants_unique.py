"""Guards the single-source-of-truth rule for shared DSP scalar constants (refactor stage S1)."""

import ast
from pathlib import Path

from src.dsp_math import DspConstants


class ConstantsGuardConfig:
    """Names reserved to DspConstants and the folders scanned for redefinitions."""

    RESERVED: tuple = (
        "UNITY",
        "HALF",
        "MS_PER_SEC",
        "TWO_PI",
        "DB_BASE",
        "DB_AMP_FACTOR",
        "DB_POWER_FACTOR",
        "DB_POWER_MULT",
        "DB_DIVISOR",
        "DB_MULTIPLIER",
    )
    ZERO_ALIASES: tuple = ("ZERO",)
    SCAN_DIRS: tuple = ("src/dsp", "src/dsp_nodes", "src/dsp_math")
    OWNER_FILE: str = "dsp_constants/dsp_constants.py"
    UNITY_VALUE: float = 1.0
    DB_AMP: float = 20.0
    DB_POW: float = 10.0


class TestDspConstantsUnique:
    """No module in src/dsp other than constants.py may define a reserved scalar constant."""

    @classmethod
    def _defined_names(cls, path: Path) -> list:
        """Return class-level annotated assignment names in a source file."""
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found: list = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for stmt in node.body:
                    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                        found.append(stmt.target.id)
        return found

    def test_values_are_canonical(self) -> None:
        assert DspConstants.UNITY == ConstantsGuardConfig.UNITY_VALUE
        assert DspConstants.DB_AMP_FACTOR == ConstantsGuardConfig.DB_AMP
        assert DspConstants.DB_POWER_FACTOR == ConstantsGuardConfig.DB_POW

    def test_no_redefinition_outside_owner(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        reserved = (
            set(ConstantsGuardConfig.RESERVED)
            | set(ConstantsGuardConfig.ZERO_ALIASES)
            | {"ZERO_FLOAT"}
        )
        owner = repo / "src" / "dsp_math" / ConstantsGuardConfig.OWNER_FILE
        offenders: list = []
        for scan_dir in ConstantsGuardConfig.SCAN_DIRS:
            for path in sorted((repo / scan_dir).rglob("*.py")):
                if path == owner:
                    continue
                for name in self._defined_names(path):
                    if name in reserved:
                        offenders.append(f"{path.name}:{name}")
        assert offenders == []
