"""npm run check:standards fails on a violation and when it finds no frontend to scan."""

from pathlib import Path

import pytest

from tools.check_frontend_standards import FrontendStandardsCli


class TestFrontendStandardsCli:
    """The exit code that the commit hook and CI read."""

    def test_a_violation_fails(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """A class without a project prefix is printed and gives exit code 1."""
        try:
            source = tmp_path / "frontend" / "app" / "src"
            source.mkdir(parents=True)
            (source / "page.styl").write_text(".primary\n  color red\n", encoding="utf-8")
            assert FrontendStandardsCli.s_Main(tmp_path) == 1
            assert ".primary" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_frontend_fails(self, tmp_path: Path) -> None:
        """Scanning nothing is an error, not a pass."""
        try:
            assert FrontendStandardsCli.s_Main(tmp_path) == 1
        except Exception:
            raise
        finally:
            pass

    def test_the_default_root_holds_the_frontend(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Without an argument the frontend folder of this repository is scanned and passes."""
        try:
            assert FrontendStandardsCli.s_Main() == 0, capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass
