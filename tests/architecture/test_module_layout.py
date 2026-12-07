"""One-class-per-file layout guard and node package public-name snapshots (refactor stage S4.3)."""

import ast
from pathlib import Path

import src.dsp_nodes.aec as aec_pkg
import src.dsp_nodes.compressor as comp_pkg
import src.dsp_nodes.gate as gate_pkg
import src.dsp_nodes.highpass as hpf_pkg
import src.dsp_nodes.limiter as limiter_pkg
from tests.architecture.layout_rules import LayoutRules

REPO = Path(__file__).resolve().parents[2]


class TestModuleLayout:
    """Layout rules."""

    def test_one_class_per_file_except_listed_bundles(self) -> None:
        """Verify every non-enum Python module declares at most one top-level class."""
        try:
            offenders: list[str] = []
            for lib in LayoutRules.LIBRARIES:
                for path in sorted((REPO / "src" / lib).rglob("*.py")):
                    if path.name == "enums.py":
                        continue
                    rel = path.relative_to(REPO).as_posix()
                    classes = [
                        n.name
                        for n in ast.parse(path.read_text(encoding="utf-8")).body
                        if isinstance(n, ast.ClassDef)
                    ]
                    if len(classes) > 1 and rel not in LayoutRules.ALLOWED_MULTI_CLASS:
                        offenders.append(f"{rel}: {classes}")
            assert offenders == []
        except Exception:
            raise
        finally:
            pass

    def test_allowed_list_has_no_stale_entries(self) -> None:
        """Verify multi-class exception list contains no obsolete entries."""
        try:
            for rel in LayoutRules.ALLOWED_MULTI_CLASS:
                classes = [
                    n
                    for n in ast.parse((REPO / rel).read_text(encoding="utf-8")).body
                    if isinstance(n, ast.ClassDef)
                ]
                assert len(classes) > 1, rel
        except Exception:
            raise
        finally:
            pass

    def test_aec_and_gate_public_names_unchanged(self) -> None:
        """Verify node package __all__ exports remain stable after decomposition."""
        try:
            assert set(aec_pkg.__all__) == LayoutRules.AEC_NAMES
            assert set(gate_pkg.__all__) == LayoutRules.GATE_NAMES
            assert set(comp_pkg.__all__) == LayoutRules.COMP_NAMES
            assert set(limiter_pkg.__all__) == LayoutRules.LIMITER_NAMES
            assert set(hpf_pkg.__all__) == LayoutRules.HPF_NAMES
            for name in LayoutRules.AEC_NAMES:
                assert hasattr(aec_pkg, name)
            for name in LayoutRules.GATE_NAMES:
                assert hasattr(gate_pkg, name)
            for name in LayoutRules.COMP_NAMES:
                assert hasattr(comp_pkg, name)
            for name in LayoutRules.LIMITER_NAMES:
                assert hasattr(limiter_pkg, name)
            for name in LayoutRules.HPF_NAMES:
                assert hasattr(hpf_pkg, name)
        except Exception:
            raise
        finally:
            pass
