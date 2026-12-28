"""The values of the picked step, its goals, and what holds for its sound in every stage."""

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class StepEditor:
    """Three tabs: how the picked step trains and until when; how long after its goals, how large
    its network may be and what comes first; and what its sound needs in every stage. Nothing has
    to scroll.
    """

    STEP: str = "Step and goals"
    MORE: str = "After the goals, size and priority"
    ALWAYS: str = "In every stage"
    CARDS: dict[str, tuple[int, ...]] = {STEP: (0, 1), MORE: (3, 4), ALWAYS: (2,)}
    GOAL_COLUMNS: int = 2

    BEST: str = "best so far"
    FRESH: str = "new networks"
    GOAL: str = "goal_"  # in front of the names of goals
    GOALS: dict[str, str] = {
        "right": "Right overall, at least %",
        "own": "Recognises its own sound, at least %",
        "others": "Refuses other voices, at least %",
        "noise": "Refuses noise, at least %",
        "rating": "Rating, at least %",
        "size": "Size, at most % of the joined network",
        "speech": "Lets speech through, at least %",
        "whisper": "Lets whispers through, at least %",
        "singing": "Lets singing through, at least %",
        "kinds": "Tells voices apart, at least %",
    }
    SOUND: tuple[tuple[str, str], ...] = (
        ("lookback", "Looks back, ms (0: off)"),
        ("apart", "Tells voices apart after, ms"),
    )
    COUNTS: tuple[tuple[str, str, str, float, float], ...] = (
        ("own", "Recognising its sound", T.SUCCESS,
         StepGoals.MOST * SoundPlan.OWN_LIMITS[0], StepGoals.MOST * SoundPlan.OWN_LIMITS[1]),
        ("others", "Refusing other voices", T.CYAN, 0.0, StepGoals.MOST),
        ("noise", "Refusing noise", T.WARNING, 0.0, StepGoals.MOST),
    )
    REPEATS: str = "Trains round after round until all goals are reached. 0: not asked."
    AFTER: tuple[tuple[str, str], ...] = (
        ("least", "Trains at least, minutes (0: off)"),
        ("more", "Generations after the goals (0: none)"),
        ("both", "With both it ends"),
    )
    ENDS: tuple[str, str] = ("at the first", "after both")
    AFTER_HINT: str = ("When all goals are reached, the round ends at once, or trains on for this. "
                       "The network then becomes smaller or better, and no goal is lost.")
    LIMITS: dict[str, str] = {
        "neurons": "Neurons at most (0: any)", "links": "Connections at most (0: any)",
        "price": "Price of the neurons at most (0: any)",
    }
    PRIORITY: dict[str, str] = {
        "": "none", "right": "right overall", "own": "own sound", "others": "refuses voices",
        "noise": "refuses noise", "score": "whole points", "neurons": "neurons",
        "links": "connections", "price": "price",
    }
    WAYS: tuple[str, str] = ("higher", "lower")
    LIMITS_HINT: str = ("A larger network is not accepted, whatever it reaches. The priority "
                        "metric brings points of its own when it gets better.")
    FOUR: str = "Only for the four sounds."
    ONCE: str = "No goal: it trains one round. Enter one, and it trains until that is reached."
    WHOLE: str = "Whole network"

    def __init__(
        self, parent: Any, on_change: Callable[[TrainingProgram], str],
        on_remove: Callable[[], Any],
    ) -> None:
        """Build the cards; on_change gets a changed copy, returns why it is refused, or ""."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[TrainingProgram], str] = on_change
            self.__m_program: TrainingProgram = TrainingProgram()
            self.__m_picked: tuple[int, str] = (0, TrainingProgram.COLUMNS[0])
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.__m_tabs: Any = self.__m_ui.CTkSegmentedButton(
                self.m_frame, values=list(self.CARDS), command=self.m_show_tab,
                font=T.s_Font(12), fg_color=T.PANEL, selected_color=T.ACCENT,
                unselected_color=T.PANEL, selected_hover_color=T.ACCENT_LIGHT,
            )
            self.__m_tabs.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
            for place, weight in enumerate((1, 2)):
                self.m_frame.grid_columnconfigure(place, weight=weight, uniform="card")
            self.__m_cards: list[tuple[Any, Any, Any, FieldSheet]] = [
                self.__m_card(place) for place in range(5)]
            self.m_sheets: tuple[FieldSheet, ...] = tuple(card[3] for card in self.__m_cards)
            self.__m_weigh: Any = self.__m_ui.CTkFrame(self.__m_cards[2][0], fg_color="transparent")
            self.__m_weigh.grid(row=0, column=1, rowspan=4, sticky="new", padx=(30, 14), pady=10)
            self.__m_weigh.grid_columnconfigure(0, weight=1)
            self.__m_ui.CTkLabel(
                self.__m_weigh, text="What counts how much", font=T.s_Font(13, True),
                text_color=T.TEXT, anchor="w",
            ).grid(row=0, column=0, sticky="ew")
            self.m_counts: SplitSliders = SplitSliders(
                self.__m_weigh, self.COUNTS, StepGoals.MOST, 1.0, self.__m_weighed, " %")
            self.m_counts.m_frame.grid(row=1, column=0, sticky="ew")
            self.__m_remove: Any = self.__m_button(0, "Remove this step", on_remove)
            self.__m_same: Any = self.__m_button(1, "Same goals for all four sounds", self.m_same)
            self.m_show_tab(self.STEP)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize StepEditor: {exc}") from exc
        finally:
            pass

    def m_show_tab(self, name: str) -> bool:
        """Show the cards of one tab."""
        try:
            self.__m_tabs.set(name)
            for place, card in enumerate(self.__m_cards):
                if place in self.CARDS[name]:
                    side, alone = self.CARDS[name].index(place), len(self.CARDS[name]) == 1
                    card[0].grid(row=1, column=side, sticky="nsew",
                                 columnspan=2 if alone else 1, padx=(10 * side, 0))
                else:
                    card[0].grid_remove()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_card(self, place: int) -> tuple[Any, Any, Any, FieldSheet]:
        """Return a card's frame, title, hint and fields."""
        try:
            frame = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            frame.grid_columnconfigure((0, 1) if place == 2 else 0, weight=1, uniform="half")
            title = self.__m_ui.CTkLabel(
                frame, text="", font=T.s_Font(15, True), text_color=T.TEXT, anchor="w"
            )
            title.grid(row=0, column=0, sticky="ew", padx=14, pady=(8, 0))
            hint = self.__m_ui.CTkLabel(
                frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=720 if place in (1, 4) else 330,
            )
            hint.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 6))
            sheet = FieldSheet(
                frame, self.__m_typed, columns=self.GOAL_COLUMNS if place in (1, 4) else 1)
            sheet.m_frame.grid(row=2, column=0, sticky="ew", padx=14)
            return frame, title, hint, sheet
        except Exception:
            raise
        finally:
            pass

    def __m_button(self, place: int, text: str, command: Callable[[], Any]) -> Any:
        """Return a button below the fields of a card."""
        try:
            button = self.__m_ui.CTkButton(
                self.__m_cards[place][0], text=text, command=command, height=28, width=130,
                fg_color=T.RAISED, hover_color=T.BORDER, font=T.s_Font(12), text_color=T.TEXT,
            )
            button.grid(row=3, column=0, sticky="w", padx=14, pady=(4, 10))
            return button
        except Exception:
            raise
        finally:
            pass

    def __m_say(self, place: int, title: str, hint: str) -> bool:
        """Set the words above a card's fields."""
        try:
            self.__m_cards[place][1].configure(text=title)
            self.__m_cards[place][2].configure(text=hint)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_show(
        self, program: TrainingProgram, picked: tuple[int, str],
        values: dict[str, float | None] | None = None,
    ) -> bool:
        """Show a step; values are what its network reaches now, by the names of the goals."""
        try:
            moved = picked != self.__m_picked or program is not self.__m_program
            self.__m_program, self.__m_picked = program, picked
            place, column = picked
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
            step = program.m_rows[place].get(column) if place < len(program.m_rows) else None
            sound = column in TrainingProgram.SOUNDS
            nothing = "No stage yet" if not program.m_rows else f"Stage {place + 1} \u00b7 {title}"
            self.__m_say(0, nothing, "" if step else "Click a + in the table to train it here.")
            plain, none = ("", ""), ()
            fields: list[tuple[Any, ...]] = []
            if step is not None:
                names = tuple(T.METHODS[method.value][0] for method in
                              TrainingProgram.METHODS[column])
                fields = [("method", "Method", T.METHODS[step.m_method.value][0], names, plain)]
                if sound:
                    fields += [
                        ("fresh", "Starts from", self.FRESH if step.m_fresh else self.BEST,
                         (self.BEST, self.FRESH), plain),
                    ]
                if step.m_method != TrainingMethod.JOIN:
                    fields += [("minutes", "Minutes of a round", f"{step.m_minutes:g}", none,
                                plain)]
                if sound:
                    fields += [("place", "Order in the stage", str(step.m_place), none, plain)]
            self.m_sheets[0].m_show(fields, moved)
            self.__m_show_goals(step, column, values or {}, moved)
            self.__m_show_more(step if sound else None, values or {}, moved)
            plan, fields = program.m_sounds.get(column), []
            if plan is not None:
                shown = {"lookback": plan.m_lookback, "apart": plan.m_apart}
                fields = [(name, label, f"{shown[name]:g}", none, plain)
                          for name, label in self.SOUND]
                counts = {"own": StepGoals.MOST * plan.m_own,
                          "others": StepGoals.MOST * plan.m_others}
                if "noise" in StepGoals.s_Names(column):
                    counts["noise"] = max(0.0, StepGoals.MOST - sum(counts.values()))
                self.__m_weigh.grid()
                self.m_counts.m_show(counts, moved)
            else:
                self.__m_weigh.grid_remove()
            fields += [("sure", "A sure voice opens in spite of noise from, %",
                        f"{100.0 * program.m_sure:g}", none, plain)]
            self.__m_say(
                2, f"{title} in every stage" if sound else self.WHOLE,
                "Refusing noise can count little: the noise network helps there." if sound else "",
            )
            self.m_sheets[2].m_show(fields, moved)
            if step is None:
                self.__m_remove.grid_remove()
            else:
                self.__m_remove.grid()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_show_goals(
        self, step: ProgramStep | None, column: str, values: dict[str, float | None], moved: bool
    ) -> bool:
        """The goals of the column, with what is reached beside them."""
        try:
            fields: list[tuple[Any, ...]] = []
            joining = step is not None and step.m_method == TrainingMethod.JOIN
            if step is not None:
                asked, away = step.m_goals.m_asked(), step.m_goals.m_missing(values)
                for name in StepGoals.s_Names(column):
                    now = values.get(name)
                    colour = T.MUTED if name not in asked else (
                        T.WARNING if name in away else T.SUCCESS
                    )
                    note = ("" if now is None else f"now {now:.1f}", colour)
                    fields.append((self.GOAL + name, self.GOALS[name],
                                   f"{asked.get(name, 0.0):g}", (), note))
                fields.append(("most", "Gives up after rounds (0: never)", str(step.m_most), (),
                               ("", "")))
            hint = "" if step is None else self.REPEATS if step.m_goals.m_asked() else self.ONCE
            if joining and column == TrainingProgram.JOINED:
                hint += " When a goal is missed, the sounds of this stage train again."
            self.__m_say(1, "Repeats until", hint)
            if step is not None and column in TrainingProgram.SOUNDS:
                self.__m_same.grid()
            else:
                self.__m_same.grid_remove()
            return self.m_sheets[1].m_show(fields, moved)
        except Exception:
            raise
        finally:
            pass

    def __m_show_more(
        self, step: ProgramStep | None, values: dict[str, float | None], moved: bool
    ) -> bool:
        """What happens after the goals, the size limits and the metric that comes first."""
        try:
            after: list[tuple[Any, ...]] = []
            limits: list[tuple[Any, ...]] = []
            if step is not None:
                goals, plain = step.m_goals, ("", "")
                texts = {"least": f"{step.m_least:g}", "more": str(step.m_more),
                         "both": self.ENDS[step.m_both]}
                after = [(name, label, texts[name], self.ENDS if name == "both" else (), plain)
                         for name, label in self.AFTER
                         if name != "both" or (step.m_least and step.m_more)]
                asked, away = goals.m_asked(), goals.m_missing(values)
                for name, label in self.LIMITS.items():
                    now = values.get(name)
                    colour = T.MUTED if name not in asked else (
                        T.WARNING if name in away else T.SUCCESS)
                    note = ("" if now is None else f"now {now:,.0f}", colour)
                    limits.append((self.GOAL + name, label, f"{asked.get(name, 0.0):g}", (), note))
                limits.append(("priority", "Priority metric", self.PRIORITY[goals.m_priority],
                               tuple(self.PRIORITY.values()), plain))
                if goals.m_priority:
                    limits += [
                        ("lower", "Make it", self.WAYS[goals.m_lower], self.WAYS, plain),
                        ("weight", "Counts beside the points, %", f"{goals.m_weight:g}", (),
                         plain)]
            self.__m_say(3, "After the goals", self.AFTER_HINT if step else self.FOUR)
            self.__m_say(4, "Size limits and priority", self.LIMITS_HINT if step else self.FOUR)
            self.m_sheets[3].m_show(after, moved)
            return self.m_sheets[4].m_show(limits, moved)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Number(name: str, value: str) -> float:
        """Return a typed number; raises ValueError saying what is wrong."""
        try:
            number = float(value.strip().replace(",", ".").rstrip("% "))
        except ValueError as exc:
            raise ValueError(f"'{value}' is not a number") from exc
        else:
            if name in ("place", "most", "more") and number != int(number):
                raise ValueError(f"'{value}' is not a whole number")
            return number
        finally:
            pass

    def m_changed(self, name: str, value: str) -> TrainingProgram:
        """Return a copy of the program with one other value; raises ValueError saying why not."""
        try:
            made = TrainingProgram.s_FromDict(self.__m_program.m_to_dict())
            place, column = self.__m_picked
            if name == "sure":
                number = self.s_Number(name, value)
                if not 50.0 <= number <= 99.0:
                    raise ValueError("A sure voice: must be from 50 to 99 %")
                made.m_sure = number / 100.0
                return made
            if name in dict(self.SOUND):
                number = self.s_Number(name, value)
                change: dict[str, Any] = {f"m_{name}": number}
                made.m_sounds[column] = replace(made.m_sounds[column], **change)
                return made
            step = made.m_rows[place][column]
            if name == "method":
                method = next(key for key, shown in T.METHODS.items() if shown[0] == value)
                step = replace(step, m_method=TrainingMethod(method))
            elif name == "fresh":
                step = replace(step, m_fresh=value == self.FRESH)
            elif name == "both":
                step = replace(step, m_both=value == self.ENDS[1])
            elif name in ("priority", "lower", "weight"):
                step = replace(step, m_goals=self.__m_first(step.m_goals, name, value))
            elif name.startswith(self.GOAL):
                goal = f"m_{name.removeprefix(self.GOAL)}"
                asked: dict[str, Any] = {goal: self.s_Number(name, value)}
                step = replace(step, m_goals=replace(step.m_goals, **asked))
            elif name in ("minutes", "least", "place", "most", "more"):
                number = self.s_Number(name, value)
                whole = name in ("place", "most", "more")
                change = {f"m_{name}": int(number) if whole else number}
                step = replace(step, **change)
            made.m_rows[place][column] = step
            return made
        except (KeyError, IndexError, StopIteration) as exc:
            raise ValueError(f"this cannot be changed here: {exc}") from exc
        finally:
            pass

    def __m_first(self, goals: StepGoals, name: str, value: str) -> StepGoals:
        """Return goals with another metric that comes first, its direction or its weight.

        A new metric begins with the direction that is usual for it.
        """
        try:
            if name == "lower":
                return replace(goals, m_lower=value == self.WAYS[1])
            if name == "weight":
                return replace(goals, m_weight=self.s_Number(name, value))
            metric = next(key for key, shown in self.PRIORITY.items() if shown == value)
            return replace(goals, m_priority=metric, m_lower=metric in StepGoals.LIMITS)
        except Exception:
            raise
        finally:
            pass

    def __m_typed(self, name: str, value: str) -> str:
        """Use a value of a field; returns why it cannot be used, or an empty text."""
        try:
            return self.__m_on_change(self.m_changed(name, value))
        except ValueError as exc:
            return AppLog.s_Expected(exc, str(exc))
        finally:
            pass

    def __m_weighed(self, counts: dict[str, float]) -> str:
        """Use what counts how much; refusing noise is what the other two leave."""
        try:
            made = TrainingProgram.s_FromDict(self.__m_program.m_to_dict())
            column = self.__m_picked[1]
            made.m_sounds[column] = replace(
                made.m_sounds[column], m_own=round(counts["own"] / StepGoals.MOST, 6),
                m_others=round(counts["others"] / StepGoals.MOST, 6))
            return self.__m_on_change(made)
        except (KeyError, ValueError) as exc:
            return AppLog.s_Expected(exc, str(exc))
        finally:
            pass

    def m_same(self) -> bool:
        """Give all four sounds of the stage the goals of the picked one, where they have them."""
        try:
            made = TrainingProgram.s_FromDict(self.__m_program.m_to_dict())
            place, column = self.__m_picked
            row, step = made.m_rows[place], made.m_rows[place][column]
            wanted = step.m_goals.m_to_dict()
            for sound in TrainingProgram.SOUNDS:
                if sound in row:
                    names = StepGoals.s_Names(sound)
                    goals = {name: value for name, value in wanted.items()
                             if name in names or name not in StepGoals.SPECIALIST}
                    if goals.get("priority") == "noise" and "noise" not in names:
                        del goals["priority"]
                    row[sound] = replace(
                        row[sound], m_goals=StepGoals.s_FromDict(goals), m_most=step.m_most,
                        m_least=min(step.m_least, row[sound].m_minutes), m_more=step.m_more,
                        m_both=step.m_both)
            problem = self.__m_on_change(made)
            self.m_sheets[1].m_problem.configure(text=problem)
            return not problem
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
