"""The new controls do the same as today's, with calls and with the mouse."""

import random
import sys
from collections.abc import Callable, Iterator
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tools.desktop_ui.curve_plot import CurvePlot
from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.line_table import LineTable
from tools.desktop_ui.progress_drawing import ProgressDrawing
from tools.desktop_ui.reward_sliders import RewardSliders
from tools.desktop_ui.segment_choice import SegmentChoice
from tools.desktop_ui.slider_group import SliderGroup
from tools.vad_training.curve_editor import CurveEditor
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.torch_module_host import TorchModuleHost

pytest.importorskip("dearpygui")
pytest.importorskip("customtkinter")
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestControls:
    """One control at a time in a window of its own."""

    PARTS: tuple[tuple[str, str, str, float, float], ...] = tuple(
        (name, name, "#38bdf8", 0.0, GoalPoints.TOTAL) for name in ("own", "others", "noise"))
    START: dict[str, float] = {"own": 2000.0, "others": 2000.0, "noise": 1000.0}

    @staticmethod
    def c_Play(
        make: Callable[[int, DesktopTheme], Any],
        steps: Callable[[DesktopScript, Any], Iterator[Any]],
    ) -> bool:
        """Show one control and play the steps."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            problems: list[str] = []
            loop, made = DesktopLoop(problem=problems.append), list[Any]()

            def Build() -> bool:
                """The control alone in the window."""
                with ui.window(no_scrollbar=True) as window:
                    pass
                made.append(make(window, loop.m_theme))
                ui.set_primary_window(window, True)
                return True

            def Steps(script: DesktopScript) -> Iterator[Any]:
                """Wait until everything has its place."""
                for _ in range(4):
                    yield
                yield from steps(script, made[0])

            script = DesktopScript(loop, Steps)
            assert loop.m_run("control", (760, 640), Build) == 0 and script.m_check()
            assert problems == []
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Today(make: Callable[[Any], Any], use: Callable[[Any], Any]) -> Any:
        """Use a control of today's window; it is gone before Dear PyGui begins.

        Both in one thread would take each other's messages.
        """
        ui: Any = TorchModuleHost().m_require("customtkinter")
        QuietWindow.s_Hold()
        window = QuietWindow.s_Open(ui.CTk)
        try:
            window.withdraw()
            return use(make(window))
        except Exception:
            raise
        finally:
            window.destroy()

    def test_sliders_like_today(self) -> None:
        """The same random moves, locks and refusals give the same values."""
        try:
            def Use(group: Any) -> list[Any]:
                """Move, lock and refuse; returns every state."""
                dice, states = random.Random(3), []
                group.m_show(self.START, True)
                for turn in range(120):
                    name, value = dice.choice(list(self.START)), dice.uniform(0, GoalPoints.TOTAL)
                    answer[0] = "no" if turn % 7 == 0 else ""
                    if dice.random() < 0.2:
                        group.m_lock(name)
                    group.m_slide(name, value / 2.0)
                    group.m_slide(name, value)
                    states.append((group.m_release(), dict(group.m_values), set(group.m_locked)))
                return states

            answer, told = [""], list[dict[str, float]]()

            def Take(values: dict[str, float]) -> str:
                """Note the values handed over, or refuse them."""
                told.append(values)
                return answer[0]

            today = self.c_Today(lambda window: SplitSliders(
                window, self.PARTS, GoalPoints.TOTAL, 10.0, Take), Use)
            count = len(told)

            def Steps(_: DesktopScript, group: SliderGroup) -> Iterator[Any]:
                """The same with the new one."""
                assert Use(group) == today
                assert told[count:] == told[:count] and count > 30
                yield

            assert self.c_Play(lambda parent, theme: SliderGroup(
                parent, self.PARTS, GoalPoints.TOTAL, 10.0, Take, theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_sliders_with_the_mouse(self) -> None:
        """A drag is reported once, when the mouse is let go; a locked slider stays."""
        try:
            told: list[dict[str, float]] = []

            def Steps(script: DesktopScript, group: SliderGroup) -> Iterator[Any]:
                """Drag, lock with the button, and drag again."""
                group.m_show(self.START, True)
                yield
                slider = group.m_sliders["own"]
                yield from script.m_mouse(script.m_point(slider, 0.4), script.m_point(slider, 0.7))
                assert len(told) == 1 and 3000.0 < told[0]["own"] < 4000.0
                assert sum(told[0].values()) == GoalPoints.TOTAL
                assert told[0]["others"] == pytest.approx(2.0 * told[0]["noise"], abs=20.0)
                yield from script.m_mouse(script.m_point(group.m_locks["own"]))
                assert group.m_locked == {"own"}
                yield from script.m_mouse(script.m_point(slider, 0.7), script.m_point(slider, 0.2))
                assert len(told) == 1 and group.m_values == told[0]

            assert self.c_Play(lambda parent, theme: SliderGroup(
                parent, self.PARTS, GoalPoints.TOTAL, 10.0,
                lambda values: "" if told.append(values) is None else "", theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_curve_like_today(self) -> None:
        """Dragging, adding, removing and typing give the same curves as CurveEditor."""
        try:
            told: list[GoalCurve] = []

            def Take(curve: GoalCurve) -> str:
                """Note what was handed over."""
                told.append(curve)
                return ""

            def Use(plot: Any, drag: Callable[[int, float, float], Any]) -> list[Any]:
                """Change the curve in every way; returns every state."""
                dice, states = random.Random(8), []
                for _ in range(150):
                    place = dice.randrange(len(plot.m_curve.m_points))
                    way, worth = dice.uniform(0.0, 2.0), dice.uniform(0.0, 150.0)
                    kind, said = dice.randrange(4), ""
                    if kind == 0:
                        plot.m_add(way)
                    elif kind == 1 and len(plot.m_curve.m_points) > 5:
                        plot.m_remove(place)
                    elif kind == 2:
                        said = plot.m_type(place, way, worth)
                    elif not plot.m_curve.m_is_fixed(place):
                        drag(place, way, worth)
                        plot.m_release()
                    states.append((kind, bool(said), plot.m_curve))
                return states

            def Today(plot: CurveEditor) -> list[Any]:
                """The mouse of today's editor takes places on its canvas."""
                def Drag(place: int, way: float, worth: float) -> bool:
                    """Take a point there and move it."""
                    plot.m_press(*plot.m_place(*plot.m_curve.m_points[place]))
                    return plot.m_drag(*plot.m_place(round(way, 2), round(worth)))
                return Use(plot, Drag)

            today = self.c_Today(lambda window: CurveEditor(window, Take, 1.0), Today)
            count = len(told)

            def Steps(_: DesktopScript, plot: CurvePlot) -> Iterator[Any]:
                """The same with the new one."""
                assert Use(plot, plot.m_drag) == today
                assert told[count:] == told[:count] and count > 40
                yield

            assert self.c_Play(lambda parent, theme: CurvePlot(parent, Take, theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_curve_with_the_mouse(self) -> None:
        """A point is dragged, one added and removed by clicks, and one typed."""
        try:
            told: list[GoalCurve] = []

            def Steps(script: DesktopScript, plot: CurvePlot) -> Iterator[Any]:
                """Use every way to change the curve."""
                def Place(way: float, worth: float) -> tuple[int, int]:
                    """Return a point of the curve on the screen, measured from two fixed ones."""
                    left, top = script.m_ui.get_item_rect_min(plot.m_plot)
                    wide, high = script.m_ui.get_item_rect_size(plot.m_plot)
                    return round(left + wide * ways[0] + wide * ways[1] * way), round(
                        top + high * worths[0] - high * worths[1] * worth)

                ways, worths = [0.0, 0.0], [0.0, 0.0]
                spots = []
                for across, down in ((0.3, 0.3), (0.8, 0.7)):  # where the plot says these are
                    yield from script.m_hover(script.m_point(plot.m_plot, across, down))
                    spots.append((across, down, *script.m_ui.get_plot_mouse_pos()))
                (a1, d1, w1, v1), (a2, d2, w2, v2) = spots
                ways[1] = (a2 - a1) / (w2 - w1)
                ways[0] = a1 - ways[1] * w1
                worths[1] = (d2 - d1) / (v1 - v2)
                worths[0] = d1 + worths[1] * v1
                yield from script.m_mouse(Place(0.625, 30.0), Place(0.5, 60.0))
                assert len(told) == 1, "reported once"
                way, worth = told[0].m_points[1]
                assert way == pytest.approx(0.5, abs=0.03) and worth == pytest.approx(60, abs=3)
                count = len(told[0].m_points)
                yield from script.m_mouse(Place(1.65, told[0].m_worth(1.65)))
                assert len(told[-1].m_points) == count + 1, "a click on the line adds one"
                yield from script.m_mouse(Place(1.65, told[0].m_worth(1.65)), right=True)
                assert len(told[-1].m_points) == count
                for _ in range(3):
                    yield
                yield from script.m_type(plot.m_fields.m_fields[1, 1].m_item, "20")
                assert told[-1].m_points[1][1] == 20.0
                yield from script.m_mouse(script.m_point(plot.m_reset))
                assert told[-1] == GoalCurve()

            assert self.c_Play(lambda parent, theme: CurvePlot(
                parent, lambda curve: "" if told.append(curve) is None else "", theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_choice(self) -> None:
        """A press picks a name and tells it once."""
        try:
            told: list[str] = []

            def Steps(script: DesktopScript, choice: SegmentChoice) -> Iterator[Any]:
                """Press the second name twice."""
                assert choice.m_picked == "one"
                for _ in range(2):
                    yield from script.m_mouse(script.m_point(choice.m_buttons["two"]))
                assert told == ["two"] and choice.m_picked == "two"

            assert self.c_Play(lambda parent, theme: SegmentChoice(
                parent, ("one", "two"), told.append, theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_progress(self) -> None:
        """Rounds with many values, one and none are drawn; the same again changes nothing."""
        try:
            def Steps(script: DesktopScript, chart: ProgressDrawing) -> Iterator[Any]:
                """Show nothing, then three rounds."""
                assert not chart.m_show([]) and chart.m_fit(500)
                steps = [{"name": f"1.{len(values)}", "colour": "#38bdf8", "values": values,
                          "minutes": 10.0, "used": 1.0, "goal": 0.7}
                         for values in ([0.6, 0.7, 0.8], [0.9], [])]
                assert chart.m_show(steps) and not chart.m_show(list(steps))
                assert len(script.m_ui.get_item_children(chart.m_item, 2)) > 60, "with dashes"
                yield

            assert self.c_Play(ProgressDrawing, Steps)
        except Exception:
            raise
        finally:
            pass

    def test_rewards(self) -> None:
        """A slider and typed numbers move the others along; nonsense is put back."""
        try:
            told: list[GoalRewards] = []

            def Steps(script: DesktopScript, rewards: RewardSliders) -> Iterator[Any]:
                """The button, a field, a slider."""
                yield from script.m_mouse(script.m_point(rewards.m_usual))
                assert told == [GoalRewards(GoalRewards.USUAL)]
                yield from script.m_type(rewards.m_fields[1].m_item, "3500")
                assert told[-1].m_points == (700.0, 3500.0, 3500.0, 5000.0)
                assert not rewards.m_type(0, "many") and rewards.m_rewards == told[-1]
                assert not rewards.m_type(0, "nan") and not rewards.m_type(0, "inf")
                slider, before = rewards.m_sliders[3], len(told)
                yield from script.m_mouse(script.m_point(slider, 0.5), script.m_point(slider, 0.2))
                assert len(told) == before + 1
                assert told[-1].m_points[3] == told[-1].m_points[1] < 3000.0

            assert self.c_Play(lambda parent, theme: RewardSliders(
                parent, lambda new: "" if told.append(new) is None else "", theme), Steps)
        except Exception:
            raise
        finally:
            pass

    def test_list(self) -> None:
        """Thousands of lines; one is picked with the mouse; headings cannot be."""
        try:
            picked: list[str] = []
            lines: list[tuple[str, tuple[str, ...], str]] = [
                ("#1", ("Program 1", ""), "head"), *(
                (f"k{place}", (f"Round {place}", f"{place:,}"), "good") for place in range(4000))]

            def Steps(script: DesktopScript, table: LineTable) -> Iterator[Any]:
                """Show, pick, and show again with more lines."""
                assert table.m_show(lines, "k0") and not table.m_show(lines, "k0")
                for _ in range(3):
                    yield
                rows = script.m_ui.get_item_children(table.m_table, 1)
                cells = [script.m_ui.get_item_children(row, 1)[0] for row in rows[:4]]
                yield from script.m_mouse(script.m_point(cells[3], 0.1))
                assert picked == ["k2"] == [table.m_picked]
                assert [script.m_ui.get_value(cell) for cell in cells] == [False] * 3 + [True]
                yield from script.m_mouse(script.m_point(cells[0], 0.1))
                assert picked == ["k2"] and not table.m_pick("#1") and not table.m_pick("gone")
                assert table.m_show([lines[0], ("new", ("Round", "1"), "busy"), *lines[1:]], "k2")
                assert table.m_picked == "k2"
                yield

            assert self.c_Play(lambda parent, theme: LineTable(
                parent, (("Training", 0), ("Points", 70)), picked.append, theme), Steps)
        except Exception:
            raise
        finally:
            pass
