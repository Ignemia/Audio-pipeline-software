"""Page: split of the points, curve and rewards of the practice copy."""

from dataclasses import replace
from typing import Any

from tools.desktop_ui.curve_plot import CurvePlot
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.number_field import NumberField
from tools.desktop_ui.reward_sliders import RewardSliders
from tools.desktop_ui.segment_choice import SegmentChoice
from tools.desktop_ui.slider_group import SliderGroup
from tools.vad_training.change_history import ChangeHistory
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.rating_panel import RatingPanel
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost


class EvaluationTrial:
    """The two ratings, one at a time. Nothing here reaches a training."""

    KINDS: dict[str, str] = {
        "Whole network": StudioSettings.WHOLE, "In its stage": StudioSettings.STAGE}
    LEFT_WIDE: int = 440  # at 100 %
    APART: int = 28  # between the two halves
    GOAL_HIGH: int = 26  # of a line below the points
    GOAL_WIDE: int = 72
    UNDO: tuple[tuple[str, bool], ...] = (("\u21b6", True), ("\u21b7", False))

    def __init__(
        self, parent: int | str, head: int | str, theme: DesktopTheme, settings: StudioSettings,
        history: ChangeHistory, kind: str,
    ) -> None:
        """Build the page, and undo and redo in head; history remembers the state, see s_State."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_settings: StudioSettings = settings
            self.__m_history: ChangeHistory = history
            self.m_kind: str = kind
            self.m_back, self.m_again = (
                self.__m_undo_button(head, sign, back, theme) for sign, back in self.UNDO)
            whole = theme.m_panel(parent, -1)
            self.m_choice: SegmentChoice = SegmentChoice(
                whole, tuple(self.KINDS), lambda title: self.m_pick(self.KINDS[title]), theme)
            self.m_choice.m_set(next(title for title, name in self.KINDS.items() if name == kind))
            self.m_hint: int = ui.add_text(
                "", parent=whole, color=DesktopTheme.s_Colour("MUTED"))
            ui.bind_item_font(self.m_hint, theme.m_font(11))
            with ui.group(horizontal=True, parent=whole,
                          horizontal_spacing=theme.m_px(self.APART)):
                left, right = (theme.m_plain(ui.top_container_stack(), wide)
                               for wide in (theme.m_px(self.LEFT_WIDE), -1))
            self.m_areas: tuple[int, ...] = (whole, left, right)  # nothing may need scrolling
            self.m_side: SegmentChoice = SegmentChoice(
                left, (RatingPanel.SPLIT, RatingPanel.REWARDS), self.m_turn, theme)
            ui.add_spacer(parent=left, height=theme.m_px(2))
            self.m_split: SliderGroup = SliderGroup(
                left, tuple((*part, 0.0, GoalPoints.TOTAL) for part in RatingPanel.PARTS),
                GoalPoints.TOTAL, RatingPanel.STEP, lambda split: self.__m_store(m_split=split),
                theme)
            self.m_goals: dict[str, NumberField] = {}
            self.__m_build_goals(left, theme)
            self.m_rewards: RewardSliders = RewardSliders(
                left, lambda rewards: self.__m_store(m_rewards=rewards), theme)
            self.m_curve: CurvePlot = CurvePlot(
                right, lambda curve: self.__m_store(m_curve=curve), theme)
            self.m_turn(RatingPanel.SPLIT)
            self.m_refresh(True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvaluationTrial: {exc}") from exc
        finally:
            pass

    def __m_undo_button(
        self, head: int | str, sign: str, back: bool, theme: DesktopTheme
    ) -> int:
        """Return one of the two arrows."""
        try:
            button = theme.m_button(head, sign, lambda: self.m_undo(back), 34, 34)
            self.__m_ui.bind_item_font(button, theme.m_symbols)
            return button
        except Exception:
            raise
        finally:
            pass

    def __m_build_goals(self, left: int | str, theme: DesktopTheme) -> bool:
        """The goals that the whole network is held against."""
        try:
            ui, wide = self.__m_ui, theme.m_px(self.LEFT_WIDE)
            self.__m_goal_lines: int = ui.add_group(parent=left)
            for name, label, _ in RatingPanel.PARTS:
                line = theme.m_plain(self.__m_goal_lines, wide, theme.m_px(self.GOAL_HIGH))
                ui.add_text(f"{label}, goal %", parent=line, pos=(0, 0))
                self.m_goals[name] = NumberField(
                    line, self.GOAL_WIDE, lambda text, name=name: self.m_goal(name, text), theme,
                    (theme.m_px(SliderGroup.WIDE - self.GOAL_WIDE), 0))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_goal(self, name: str, text: str) -> bool:
        """Take a typed goal of the whole network; one that cannot be used is put back."""
        try:
            number = float(text.strip().replace(",", ".").rstrip("% "))
            goals = self.__m_settings.m_scheme(self.m_kind).m_goals
            problem = self.__m_store(m_goals={**goals, name: number})
        except ValueError:
            problem = text
        finally:
            pass
        self.m_refresh()
        return not problem

    def m_turn(self, side: str) -> bool:
        """Show the split of the points or the rewards."""
        try:
            self.m_side.m_set(side)
            points = side == RatingPanel.SPLIT
            for frame, shown in (
                (self.m_split.m_frame, points), (self.m_rewards.m_frame, not points),
                (self.__m_goal_lines, points and self.m_kind == StudioSettings.WHOLE),
            ):
                self.__m_ui.configure_item(frame, show=shown)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_State(settings: StudioSettings) -> dict[str, Any]:
        """Return what undo and redo can change."""
        try:
            return {StudioSettings.SCHEMES: settings.m_get(StudioSettings.SCHEMES)}
        except Exception:
            raise
        finally:
            pass

    def __m_store(self, **change: Any) -> str:
        """Store a part of the shown rating; returns why not, or an empty text."""
        try:
            scheme = replace(self.__m_settings.m_scheme(self.m_kind), **change)
            self.__m_settings.m_set_scheme(self.m_kind, scheme)
            self.__m_history.m_look(self.s_State(self.__m_settings))
            self.__m_buttons()
            return ""
        except (ValueError, OSError) as exc:
            return str(exc)
        finally:
            pass

    def __m_buttons(self) -> bool:
        """An arrow works while there is something to take back or to do again."""
        try:
            for button, back in ((self.m_back, True), (self.m_again, False)):
                self.__m_ui.configure_item(button, enabled=self.__m_history.m_count(back) > 0)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, kind: str) -> bool:
        """Show the other rating."""
        try:
            self.m_kind = kind
            self.m_choice.m_set(next(title for title, name in self.KINDS.items() if name == kind))
            self.m_turn(self.m_side.m_picked)
            return self.m_refresh(True)
        except Exception:
            raise
        finally:
            pass

    def m_undo(self, back: bool) -> bool:
        """Take the last change back, or do it again."""
        try:
            wanted = self.__m_history.m_next(back)
            if not wanted:
                return False
            for name, value in wanted.items():
                self.__m_settings.m_set(name, value)
            self.__m_history.m_move(back, self.s_State(self.__m_settings))
            return self.m_refresh()
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, anew: bool = False) -> bool:
        """Show the stored values; anew: of another rating."""
        try:
            scheme = self.__m_settings.m_scheme(self.m_kind)
            self.m_split.m_show(scheme.m_split, anew)
            self.m_rewards.m_show(scheme.m_rewards)
            for name, field in self.m_goals.items():
                field.m_set(f"{scheme.m_goals[name]:g}")
            self.__m_ui.set_value(self.m_hint, RatingPanel.HINTS[self.m_kind])
            self.m_curve.m_show(scheme.m_curve)
            return self.__m_buttons()
        except Exception:
            raise
        finally:
            pass
