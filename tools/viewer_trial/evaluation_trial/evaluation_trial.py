"""Page: split of the points, curve and rewards of the practice copy."""

from dataclasses import replace
from typing import Any

from tools.desktop_ui.curve_plot import CurvePlot
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.reward_sliders import RewardSliders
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
    PRACTICE: str = "Practice copy: nothing here changes a training or the real settings."
    LEFT_WIDE: int = 470  # at 100 %
    BACK: str = "Undo"
    AGAIN: str = "Redo"

    def __init__(
        self, parent: int | str, theme: DesktopTheme, settings: StudioSettings,
        history: ChangeHistory, kind: str,
    ) -> None:
        """Build the page; history remembers this page's state, see m_state."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_settings: StudioSettings = settings
            self.__m_history: ChangeHistory = history
            self.m_kind: str = kind
            titles = {name: title for title, name in self.KINDS.items()}
            with ui.group(horizontal=True, parent=parent):
                self.m_choice: int = ui.add_radio_button(
                    list(self.KINDS), horizontal=True, default_value=titles[kind],
                    callback=lambda _s, title: self.m_pick(self.KINDS[title]))
                self.m_back: int = ui.add_button(
                    label=self.BACK, callback=lambda: self.m_undo(True))
                self.m_again: int = ui.add_button(
                    label=self.AGAIN, callback=lambda: self.m_undo(False))
                ui.add_text(self.PRACTICE, color=DesktopTheme.s_Colour("WARNING"))
            with ui.group(horizontal=True, parent=parent):
                with ui.child_window(width=theme.m_px(self.LEFT_WIDE), height=-1) as left:
                    self.__m_heading("Points of the goals", theme)
                with ui.child_window(width=-1, height=-1) as right:
                    self.__m_heading("What a value is worth", theme)
            self.m_areas: tuple[int, ...] = (left, right)  # nothing here may need scrolling
            self.m_split: SliderGroup = SliderGroup(
                left, tuple((*part, 0.0, GoalPoints.TOTAL) for part in RatingPanel.PARTS),
                GoalPoints.TOTAL, RatingPanel.STEP, lambda split: self.__m_store(m_split=split),
                theme)
            ui.push_container_stack(left)
            self.__m_heading("Rewards for goals reached", theme)
            ui.pop_container_stack()
            self.m_rewards: RewardSliders = RewardSliders(
                left, lambda rewards: self.__m_store(m_rewards=rewards), theme)
            self.m_curve: CurvePlot = CurvePlot(
                right, lambda curve: self.__m_store(m_curve=curve), theme)
            self.m_refresh(True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvaluationTrial: {exc}") from exc
        finally:
            pass

    def __m_heading(self, text: str, theme: DesktopTheme) -> bool:
        """Put a title above a part."""
        try:
            self.__m_ui.bind_item_font(self.__m_ui.add_text(text), theme.m_title)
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
        """Say how many changes can be taken back and done again."""
        try:
            for button, name, back in (
                (self.m_back, self.BACK, True), (self.m_again, self.AGAIN, False)
            ):
                count = self.__m_history.m_count(back)
                self.__m_ui.configure_item(
                    button, label=f"{name} ({count})###{name}", enabled=count > 0)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, kind: str) -> bool:
        """Show the other rating."""
        try:
            self.m_kind = kind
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
            self.m_curve.m_show(scheme.m_curve)
            return self.__m_buttons()
        except Exception:
            raise
        finally:
            pass
