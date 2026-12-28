"""DeckBundleWriter: writing keeps old files, removing the stale ones says how many went."""

from pathlib import Path

from tools.docs_extractor import DeckBundleWriter, PythonAstScanner


class TestDeckBundleWriter:
    """A flowchart file of a class that is gone is removed by its own step."""

    def test_stale_flowcharts_are_removed_and_counted(self, tmp_path: Path) -> None:
        """Writing leaves the old file; the removal takes it away and returns one."""
        try:
            writer = DeckBundleWriter(tmp_path)
            ast_data: dict[str, object] = {
                "uml_bundle": {},
                "modules_bundle": {},
                "cfg_by_cls": {0: {}},
            }
            plan_data: dict[str, object] = {"phases": [], "milestones": [], "metadata": {}}
            stale = tmp_path / "docs" / "deck_data" / "cfg" / "7.json"
            stale.parent.mkdir(parents=True)
            stale.write_text("{}", encoding="utf-8")
            assert writer.m_write_all(ast_data, plan_data)
            assert writer.m_verify_plan_sync(plan_data, ast_data) == []
            assert writer.m_verify_ast_sync(ast_data) == ["Stale CFG file: 7.json"]
            assert stale.is_file()
            assert writer.m_remove_stale_cfg(ast_data) == 1
            assert [path.name for path in stale.parent.iterdir()] == ["0.json"]
        except Exception:
            raise
        finally:
            pass

    def test_a_package_without_a_layer_is_a_drift(self, tmp_path: Path) -> None:
        """A new package under src is reported until MODULE_COLUMNS names it."""
        try:
            for package in ("audio", "brandnew"):
                folder = tmp_path / "src" / package
                folder.mkdir(parents=True)
                (folder / "meter.py").write_text("class Meter:\n    pass\n", encoding="utf-8")
            drifts = DeckBundleWriter(tmp_path).m_verify_ast_sync(
                PythonAstScanner(tmp_path).m_scan()
            )
            unlayered = [drift for drift in drifts if drift.startswith("No layer")]
            assert unlayered == ["No layer for package: src.brandnew (see MODULE_COLUMNS)"]
        except Exception:
            raise
        finally:
            pass
