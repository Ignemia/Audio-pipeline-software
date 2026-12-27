"""Everything that is set in the specialists' window can be seen without scrolling."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.pick_list import PickList
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.training_program import TrainingProgram


class TestNoScrolling:
    """At the smallest size that the window can have."""

    LEAST_CURVE: int = 200  # pixels, with every point there can be

    def __m_cut(self, app: Any, top: Any) -> list[str]:
        """Return the widgets that are partly outside the window, or smaller than they need."""
        try:
            app.m_window.update()
            low = app.m_window.winfo_rooty() + app.m_window.winfo_height()
            far = app.m_window.winfo_rootx() + app.m_window.winfo_width()
            found, left = [], [top]
            while left:
                widget = left.pop()
                left += widget.winfo_children()
                if not widget.winfo_viewable():
                    continue
                kind = type(widget).__name__
                assert "Scroll" not in kind, f"{kind} is in the page"
                right = widget.winfo_rootx() + widget.winfo_width()
                bottom = widget.winfo_rooty() + widget.winfo_height()
                small = kind in ("CTkEntry", "CTkButton", "CTkSlider") and (
                    widget.winfo_height() < widget.winfo_reqheight())
                if bottom > low or right > far or small:
                    found.append(f"{widget} {right}/{far} {bottom}/{low}")
            return found
        except Exception:
            raise
        finally:
            pass

    def test_general_page(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every tab with all that it can show, also below the line that asks to confirm."""
        try:
            monkeypatch.setattr(SpecialistStudio, "SIZE", SpecialistStudio.LEAST)

            def Visit(app: Any, page: Any) -> None:
                """Open one after the other."""
                app.m_bar.grid()
                for _ in range(page.m_first.PER_PAGE + 1):  # a full page and one more
                    assert page.m_first.m_new()
                assert page.m_first.m_turn(-1)
                for tab in page.TABS:
                    assert page.m_show_tab(tab) and not self.__m_cut(app, page.m_frame), tab
                assert page.m_show_tab(page.METHODS)
                for method in page.KINDS:
                    shown: set[str] = set()
                    for part in page.PARTS:
                        assert page.m_method(method) and page.m_part(part)
                        assert not self.__m_cut(app, page.m_frame), (method, part)
                        assert page.m_methods.m_fields and not shown & set(page.m_methods.m_fields)
                        shown |= set(page.m_methods.m_fields)
                    assert {"population", "steps"} & shown, "every number is in one of the parts"
                assert page.m_show_tab(page.EVALUATION)
                for rating in page.m_rating.KINDS:
                    assert page.m_rating.m_pick(rating)
                    assert not self.__m_cut(app, page.m_frame), rating
                assert page.m_rating.m_pick("Size")
                assert page.m_rating.m_show_part(page.m_rating.PRICE)
                assert not self.__m_cut(app, page.m_frame), "the price of the neurons"
                panel = page.m_rating
                assert panel.m_pick("GRU in its stage") and panel.m_turn(panel.REWARDS)
                for beyond in (False, True):
                    while panel.m_curve.m_add(panel.m_curve.m_curve.m_widest(beyond)):
                        pass
                assert len(panel.m_curve.m_curve.m_points) == 2 * GoalCurve.SIDE + 2
                assert not self.__m_cut(app, page.m_frame), "all points that there can be"
                assert panel.m_curve.m_canvas.winfo_height() > self.LEAST_CURVE

            assert Studio().m_visit(
                Studio.c_Runs(tmp_path), monkeypatch, Visit, SpecialistStudio.GENERAL)
        except Exception:
            raise
        finally:
            pass

    def test_step_editor(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Both tabs for every column, and the list of trainings has no needless bar."""
        try:
            monkeypatch.setattr(SpecialistStudio, "SIZE", SpecialistStudio.LEAST)

            def Visit(app: Any, page: Any) -> None:
                """Pick a step of every column."""
                editor = page._StagesPage__m_editor
                for column in TrainingProgram.COLUMNS:
                    page.m_pick(0, column)
                    for tab in editor.CARDS:
                        assert editor.m_show_tab(tab)
                        assert not self.__m_cut(app, editor.m_frame), (column, tab)
                bars = [PickList(app.m_window, (("Name", 80),), print) for _ in range(2)]
                for side, (lines, one) in enumerate(zip((3, 300), bars, strict=True)):
                    one.m_frame.place(relx=0.5 * side, y=0, relwidth=0.5, relheight=0.5)
                    one.m_show([(str(k), (str(k),), "") for k in range(lines)])
                    app.m_window.update()
                    bar = [part for part in one.m_frame.winfo_children()
                           if type(part).__name__ == "CTkScrollbar"][0]
                    assert bool(bar.winfo_manager()) == (lines == 300)

            assert Studio().m_visit(Studio.c_Runs(tmp_path), monkeypatch, Visit)
        except Exception:
            raise
        finally:
            pass

    def test_experiment(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The page of the experiment before its first start."""
        try:
            monkeypatch.setattr(SpecialistStudio, "SIZE", SpecialistStudio.LEAST)

            def Visit(app: Any, page: Any) -> None:
                """Look, also below the line that asks to confirm."""
                app.m_bar.grid()
                assert not self.__m_cut(app, page.m_frame)

            assert Studio().m_visit(
                Studio.c_Runs(tmp_path), monkeypatch, Visit, SpecialistStudio.TRIAL)
        except Exception:
            raise
        finally:
            pass
