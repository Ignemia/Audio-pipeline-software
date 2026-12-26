"""Rewards for goals reached at the same time: a slider and a field for each."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.reward_sheet import RewardSheet
from tools.vad_training.torch_module_host import TorchModuleHost


class RewardSliders:
    """More goals never bring less, so a change moves the others when they are in its way."""

    FIELD_WIDE: int = 74  # at 100 %
    TITLE_WIDE: int = 160

    def __init__(
        self, parent: int | str, on_change: Callable[[GoalRewards], str], theme: DesktopTheme
    ) -> None:
        """Build a line per reward; on_change returns why it is refused, or an empty text."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_on_change: Callable[[GoalRewards], str] = on_change
            self.__m_before: GoalRewards | None = None  # when a slider was taken
            self.m_rewards: GoalRewards = GoalRewards()
            self.m_sliders: list[int] = []
            self.m_fields: list[int] = []
            self.m_frame: int = ui.add_group(parent=parent)
            for place, title in enumerate(RewardSheet.TITLES):
                self.__m_build(place, title, theme)
            with ui.group(horizontal=True, parent=self.m_frame):
                usual = " / ".join(f"{points:,.0f}" for points in GoalRewards.USUAL)
                self.m_usual: int = ui.add_button(
                    label=usual, callback=lambda: self.m_take(GoalRewards(GoalRewards.USUAL)))
                self.m_none: int = ui.add_button(
                    label="No rewards", callback=lambda: self.m_take(GoalRewards()))
            self.m_words: int = ui.add_text(
                RewardSheet.HINT, parent=self.m_frame, wrap=0, color=DesktopTheme.s_Colour("MUTED"))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RewardSliders: {exc}") from exc
        finally:
            pass

    def __m_build(self, place: int, title: str, theme: DesktopTheme) -> bool:
        """Make title, field and slider of one reward."""
        try:
            ui = self.__m_ui
            line = ui.add_group(horizontal=True, parent=self.m_frame,
                                xoffset=theme.m_px(self.TITLE_WIDE))
            ui.add_text(title, parent=line)
            with ui.group(horizontal=True, parent=line):
                field = ui.add_input_text(width=theme.m_px(self.FIELD_WIDE), decimal=True)
                slider = ui.add_slider_float(
                    width=-1, max_value=GoalRewards.MOST, format="", no_input=True, clamped=True,
                    callback=lambda _sender, value: self.m_slide(place, value))
            for item, done in ((field, lambda: self.m_type(place, ui.get_value(field))),
                               (slider, self.m_release)):
                with ui.item_handler_registry() as events:
                    ui.add_item_deactivated_after_edit_handler(callback=done)
                ui.bind_item_handler_registry(item, events)
            self.m_fields.append(field)
            self.m_sliders.append(slider)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_show(self, rewards: GoalRewards) -> bool:
        """Show rewards in sliders and fields."""
        try:
            self.m_rewards = rewards
            for slider, field, points in zip(
                self.m_sliders, self.m_fields, rewards.m_points, strict=True
            ):
                self.__m_ui.set_value(slider, points)
                self.__m_ui.set_value(field, f"{points:.0f}")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_slide(self, place: int, points: float) -> bool:
        """A slider is being moved, in whole steps; nothing is handed over yet."""
        try:
            self.__m_before = self.__m_before or self.m_rewards
            step = RewardSheet.STEP
            return self.m_show(self.__m_before.m_typed(place, step * round(points / step)))
        except Exception:
            raise
        finally:
            pass

    def m_release(self) -> bool:
        """The slider was let go."""
        try:
            before, self.__m_before = self.__m_before, None
            wanted = self.m_rewards
            if before is None:
                return False
            self.m_rewards = before
            return self.m_take(wanted)
        except Exception:
            raise
        finally:
            pass

    def m_type(self, place: int, text: str) -> bool:
        """Take a typed reward; one that cannot be used is put back."""
        try:
            return self.m_take(self.m_rewards.m_typed(
                place, float(round(float(text.strip().replace(",", "."))))))
        except (ValueError, OverflowError):
            self.m_show(self.m_rewards)
            self.__m_ui.set_value(self.m_words, f"Type a number from 0 to {GoalRewards.MOST:,.0f}.")
            return False
        finally:
            pass

    def m_take(self, rewards: GoalRewards) -> bool:
        """Hand over other rewards; refused ones are put back."""
        try:
            before = self.m_rewards
            problem = "" if rewards == before else self.__m_on_change(rewards)
            self.m_show(before if problem else rewards)
            self.__m_ui.set_value(self.m_words, problem or RewardSheet.HINT)
            return not problem and rewards != before
        except Exception:
            raise
        finally:
            pass
