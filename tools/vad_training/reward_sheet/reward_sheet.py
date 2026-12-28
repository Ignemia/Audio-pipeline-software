"""Where the user sets the rewards for goals reached at the same time."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.value_slider import ValueSlider


class RewardSheet:
    """A slider with a number for one, two, three and all goals. More goals never bring less, so
    a change moves the others along when they are in its way.
    """

    TITLES: tuple[str, ...] = (
        "One goal reached", "Two goals reached", "Three goals reached", "All goals reached",
    )
    STEP: float = 50.0  # points, when sliding
    HINT: str = ("Points on top, each number is the whole reward. All goals of a network always "
                 "bring the last one, also when it has fewer than four.")

    def __init__(self, parent: Any, on_change: Callable[[GoalRewards], str]) -> None:
        """Build sliders, words and buttons; on_change returns why it is refused, or ""."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[GoalRewards], str] = on_change
            self.m_rewards: GoalRewards = GoalRewards()
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure((0, 1), weight=1)
            self.m_sliders: list[ValueSlider] = []
            for place, title in enumerate(self.TITLES):
                slider = ValueSlider(
                    self.m_frame, title, 0.0, GoalRewards.MOST,
                    lambda points, place=place: self.m_type(place, points), step=self.STEP)
                slider.m_frame.grid(row=place, column=0, columnspan=2, sticky="ew")
                self.m_sliders.append(slider)
            self.m_words: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=400)
            self.m_words.grid(row=len(self.TITLES), column=0, columnspan=2, sticky="ew")
            usual = " / ".join(f"{points:,.0f}" for points in GoalRewards.USUAL)
            for side, (text, points) in enumerate(
                ((usual, GoalRewards.USUAL), ("No rewards", GoalRewards().m_points))
            ):
                ui.CTkButton(
                    self.m_frame, text=text, height=26, font=T.s_Font(12), fg_color=T.RAISED,
                    hover_color=T.BORDER, text_color=T.TEXT,
                    command=lambda points=points: self.m_take(GoalRewards(points)),
                ).grid(row=len(self.TITLES) + 1, column=side, sticky="ew", pady=(8, 0),
                       padx=(8 * side, 0))
            self.m_show(self.m_rewards, True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RewardSheet: {exc}") from exc
        finally:
            pass

    def m_show(self, rewards: GoalRewards, anew: bool = False) -> bool:
        """Show stored rewards; what is typed and not finished stays."""
        try:
            for slider, points, before in zip(
                self.m_sliders, rewards.m_points, self.m_rewards.m_points, strict=True
            ):
                if anew or points != before:
                    slider.m_set(points)
            if anew or rewards != self.m_rewards:
                self.m_words.configure(text_color=T.MUTED, text=(
                    f"{self.HINT} The values bring up to {GoalPoints.TOTAL:,.0f}, so a perfect "
                    f"network has {GoalPoints.TOTAL + rewards.m_most():,.0f}."))
            self.m_rewards = rewards
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_type(self, place: int, points: float) -> bool:
        """Take over one reward."""
        try:
            return self.m_take(self.m_rewards.m_typed(place, float(round(points))))
        except ValueError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_take(self, rewards: GoalRewards) -> bool:
        """Hand over new rewards; refused ones are put back."""
        try:
            before = self.m_rewards
            problem = "" if rewards == before else self.__m_on_change(rewards)
            self.m_show(before if problem else rewards, True)
            if problem:
                self.m_words.configure(text=problem, text_color=T.WARNING)
            return not problem and rewards != before
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
