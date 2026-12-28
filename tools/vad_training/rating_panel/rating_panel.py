"""How networks get their points: as a whole, in a stage, and GRUs."""

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.curve_editor import CurveEditor
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_rewards import GoalRewards
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.price_panel import PricePanel
from tools.vad_training.reward_sheet import RewardSheet
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.size_panel import SizePanel
from tools.vad_training.size_rule import SizeRule
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost


class RatingPanel:
    """One of three ratings at a time: the split of the points, numbers of its own, the curve,
    and in place of the split the rewards for goals reached at the same time.

    While a program trains, a change that concerns training is a draft until the user applies it.
    """

    KINDS: dict[str, str] = {
        "Whole network": StudioSettings.WHOLE, "In its stage": StudioSettings.STAGE,
        "GRU in its stage": StudioSettings.GRU, "Size": StudioSettings.SIZES,
    }
    HINTS: dict[str, str] = {
        StudioSettings.WHOLE: "The large number: the same in every stage, held against the goals "
        "below. It only shows how good a network is; training does not use it.",
        StudioSettings.STAGE: "The small number: held against the goals of the stage. Training "
        "breeds and keeps networks by it.",
        StudioSettings.GRU: "GRUs count like the others in their stage until you change something "
        "here. The noise limits are for the GRU of the joined network.",
        StudioSettings.SIZES: "Taken off the points in the stage, for neurons and for connections. "
        "Training breeds and keeps networks by what is left. GRUs pay nothing. The price of the "
        "neurons is for networks for one voice and Noise, and is taken off the large number too.",
    }
    PARTS: tuple[tuple[str, str, str], ...] = (
        ("own", "Own sound", T.SUCCESS), ("others", "Refuses voices", T.CYAN),
        ("noise", "Refuses noise", T.WARNING), ("right", "Right overall", T.ACCENT),
    )
    STEP: float = 10.0  # points
    SPLIT: str = "Points of the goals"
    REWARDS: str = "Rewards for goals reached"
    TEACHER: tuple[tuple[str, str], ...] = (
        ("gru_noise_most", "Joined GRU: lets through at most, % of the noise"),
        ("gru_noise_cost", "Joined GRU: noise costs up to, % of its rating"),
        ("gru_noise_error", "Joined GRU: noise in training, % of a voice"),
    )
    LEAST_NOISE: float = 5.0  # percent; a limit of 0 could not be kept
    LIKE: str = "Same as the stage"
    SIZE: str = "Neurons and connections"
    PRICE: str = "Price of the neurons"

    def __init__(
        self, parent: Any, settings: StudioSettings, is_busy: Callable[[], bool],
        on_change: Callable[[], Any], scale: float,
        best: Callable[[], dict[str, tuple[float, float]]],
    ) -> None:
        """Build the panel; on_change is called when a rating that training uses was stored."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_settings: StudioSettings = settings
            self.__m_is_busy: Callable[[], bool] = is_busy
            self.__m_on_change: Callable[[], Any] = on_change
            self.m_draft: dict[str, Any] = {}  # by kind a scheme, or None: like the stage
            self.m_kind: str = StudioSettings.WHOLE
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=2, uniform="half")
            self.m_frame.grid_columnconfigure(1, weight=3, uniform="half")
            self.m_frame.grid_rowconfigure(2, weight=1)
            self.__m_choice: Any = ui.CTkSegmentedButton(
                self.m_frame, values=list(self.KINDS), command=self.m_pick, font=T.s_Font(12),
                fg_color=T.RAISED, selected_color=T.ACCENT, unselected_color=T.RAISED,
                selected_hover_color=T.ACCENT_LIGHT,
            )
            self.__m_choice.grid(row=0, column=0, sticky="w")
            self.m_like: Any = ui.CTkButton(
                self.m_frame, text=self.LIKE, command=self.m_same, width=120, height=24,
                font=T.s_Font(11), fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT,
            )
            self.m_like.grid(row=0, column=1, sticky="e")
            self.__m_hint: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=1000,
            )
            self.__m_hint.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 6))
            left = ui.CTkFrame(self.m_frame, fg_color="transparent")
            self.__m_left: Any = left
            left.grid(row=2, column=0, sticky="new", padx=(0, 30))
            left.grid_columnconfigure(0, weight=1)
            self.m_side: str = self.SPLIT
            self.__m_sides: Any = ui.CTkSegmentedButton(
                left, values=[self.SPLIT, self.REWARDS], command=self.m_turn, font=T.s_Font(12),
                fg_color=T.RAISED, selected_color=T.ACCENT, unselected_color=T.RAISED,
                selected_hover_color=T.ACCENT_LIGHT,
            )
            self.__m_sides.grid(row=0, column=0, sticky="w", pady=(0, 8))
            self.m_split: SplitSliders = SplitSliders(
                left, tuple((*part, 0.0, GoalPoints.TOTAL) for part in self.PARTS),
                GoalPoints.TOTAL, self.STEP, self.__m_set_split,
            )
            self.m_split.m_frame.grid(row=1, column=0, sticky="ew")
            self.m_numbers: FieldSheet = FieldSheet(left, self.__m_set_number, 300)
            self.m_numbers.m_frame.grid(row=2, column=0, sticky="ew")
            self.m_rewards: RewardSheet = RewardSheet(left, self.__m_set_rewards)
            self.m_rewards.m_frame.grid(row=1, column=0, rowspan=2, sticky="new")
            self.m_turn(self.SPLIT)
            self.m_curve: CurveEditor = CurveEditor(self.m_frame, self.__m_set_curve, scale)
            self.m_curve.m_frame.grid(row=2, column=1, sticky="nsew")
            self.m_size: SizePanel = SizePanel(self.m_frame, self.__m_set_size, best)
            self.m_size.m_frame.grid(row=2, column=0, columnspan=2, sticky="new")
            self.m_price: PricePanel = PricePanel(self.m_frame, self.__m_set_price, scale)
            self.m_price.m_frame.grid(row=2, column=0, columnspan=2, sticky="new")
            self.m_part: str = self.SIZE
            self.m_parts: Any = ui.CTkSegmentedButton(
                self.m_frame, values=[self.SIZE, self.PRICE], command=self.m_show_part,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                unselected_color=T.RAISED, selected_hover_color=T.ACCENT_LIGHT,
            )
            self.m_parts.set(self.SIZE)
            self.m_parts.grid(row=0, column=1, sticky="e")
            self.m_pick(next(iter(self.KINDS)))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RatingPanel: {exc}") from exc
        finally:
            pass

    def m_pick(self, title: str) -> bool:
        """Show another rating."""
        try:
            self.m_kind = self.KINDS[title]
            self.__m_choice.set(title)
            self.__m_hint.configure(text=self.HINTS[self.m_kind])
            return self.m_refresh(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_turn(self, side: str) -> bool:
        """Show the split of the points or the rewards."""
        try:
            self.m_side = side
            self.__m_sides.set(side)
            rewards = side == self.REWARDS
            for frame in (self.m_split.m_frame, self.m_numbers.m_frame):
                (frame.grid_remove if rewards else frame.grid)()
            (self.m_rewards.m_frame.grid if rewards else self.m_rewards.m_frame.grid_remove)()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_show_part(self, part: str) -> bool:
        """Show what sizes cost, or what the neurons cost."""
        try:
            self.m_part = part
            self.m_parts.set(part)
            return self.m_refresh(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_prices(self) -> NeuronPrice:
        """Return what the neurons cost as it would be with the draft."""
        try:
            drawn = self.m_draft.get(StudioSettings.PRICE)
            return NeuronPrice.s_FromDict(
                self.__m_settings.m_get(StudioSettings.PRICE) if drawn is None else drawn)
        except Exception:
            raise
        finally:
            pass

    def __m_set_price(self, price: NeuronPrice) -> str:
        """Store what the neurons cost."""
        try:
            return "" if self.__m_take(StudioSettings.PRICE, price.m_to_dict()) else (
                "It cannot be shown.")
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def m_scheme(self, kind: str) -> PointScheme:
        """Return a rating as it would be with the draft."""
        try:
            drawn = self.m_draft.get(kind)
            if drawn is not None:
                return drawn
            known = self.__m_settings.m_get(StudioSettings.SCHEMES)
            if kind == StudioSettings.GRU and (kind in self.m_draft or kind not in known):
                return self.m_scheme(StudioSettings.STAGE)
            return self.__m_settings.m_scheme(kind)
        except Exception:
            raise
        finally:
            pass

    def __m_teacher(self) -> dict[str, float]:
        """Return the noise limits as they would be with the draft."""
        try:
            return dict(self.m_draft.get(StudioSettings.TEACHER) or self.__m_settings.m_teacher())
        except Exception:
            raise
        finally:
            pass

    def m_sizes(self) -> dict[str, SizeRule]:
        """Return what sizes cost as it would be with the draft."""
        try:
            root, drawn = self.__m_settings.m_root, self.m_draft.get(StudioSettings.SIZES) or {}
            stored = {group: StageRule.s_Size(root, group) for group, _ in SizePanel.GROUPS}
            return {group: SizeRule.s_FromDict(drawn.get(group), rule)
                    for group, rule in stored.items()}
        except Exception:
            raise
        finally:
            pass

    def __m_set_size(self, group: str, rule: SizeRule) -> str:
        """Store what sizes cost for one kind of network."""
        try:
            known = self.m_draft.get(StudioSettings.SIZES) or (
                self.__m_settings.m_get(StudioSettings.SIZES))
            self.__m_take(StudioSettings.SIZES, {**known, group: rule.m_to_dict()})
            return ""
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def __m_take(self, name: str, value: Any) -> bool:
        """Put a change into the draft; without a training it is used at once."""
        try:
            self.m_draft[name] = value
            return self.m_refresh() if self.__m_is_busy() else self.m_apply()
        except Exception:
            raise
        finally:
            pass

    def m_apply(self) -> bool:
        """Store the draft; the trainings are told by on_change."""
        try:
            for name, value in list(self.m_draft.items()):
                if name in (
                    StudioSettings.TEACHER, StudioSettings.SIZES, StudioSettings.PRICE
                ):
                    self.__m_settings.m_set(name, value)
                else:
                    self.__m_settings.m_set_scheme(name, value)
                del self.m_draft[name]
            self.__m_on_change()
            return self.m_refresh()
        except Exception:
            raise
        finally:
            pass

    def m_discard(self) -> bool:
        """Forget the draft."""
        try:
            self.m_draft = {}
            return self.m_refresh(True)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_fields(self, scheme: PointScheme) -> list[tuple[Any, ...]]:
        """Return the numbers that only this rating has."""
        try:
            plain = ("", "")
            if self.m_kind == StudioSettings.WHOLE:
                return [(name, f"{label}, goal %", f"{scheme.m_goals[name]:g}", (), plain)
                        for name, label, _ in self.PARTS]
            if self.m_kind == StudioSettings.GRU:
                known = self.__m_teacher()
                return [(name, label, f"{GoalCurve.FULL * known[name]:g}", (), plain)
                        for name, label in self.TEACHER]
            return []
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, anew: bool = False) -> bool:
        """Show the stored values, here and on the other pages."""
        try:
            settings = self.__m_settings
            ShownSchemes.s_Use(settings.m_scheme(StudioSettings.STAGE),
                               settings.m_scheme(StudioSettings.WHOLE),
                               StageRule.s_Size(settings.m_root, StudioSettings.SINGLE),
                               StageRule.s_Price(settings.m_root))
            sizes = self.m_kind == StudioSettings.SIZES
            for frame in (self.__m_left, self.m_curve.m_frame):
                (frame.grid_remove if sizes else frame.grid)()
            for frame, shown in ((self.m_parts, sizes),
                                 (self.m_size.m_frame, sizes and self.m_part == self.SIZE),
                                 (self.m_price.m_frame, sizes and self.m_part == self.PRICE)):
                (frame.grid if shown else frame.grid_remove)()
            if sizes:
                self.m_like.grid_remove()
                if self.m_part == self.PRICE:
                    return self.m_price.m_show(self.m_prices(), anew)
                return self.m_size.m_show(self.m_sizes(), anew)
            scheme = self.m_scheme(self.m_kind)
            self.m_split.m_show(scheme.m_split, anew)
            self.m_numbers.m_show(self.__m_fields(scheme), anew)
            self.m_rewards.m_show(scheme.m_rewards, anew)
            self.m_curve.m_show(scheme.m_curve)
            known = {**settings.m_get(StudioSettings.SCHEMES), **self.m_draft}
            own = self.m_kind == StudioSettings.GRU and known.get(self.m_kind) is not None
            if own:
                self.m_like.grid()
            else:
                self.m_like.grid_remove()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_store(self, **change: Any) -> str:
        """Store a part of the scheme; returns why not, or an empty text."""
        try:
            scheme = replace(self.m_scheme(self.m_kind), **change)
            if self.m_kind == StudioSettings.WHOLE:  # no training uses it
                self.__m_settings.m_set_scheme(self.m_kind, scheme)
                self.m_refresh()
            else:
                self.__m_take(self.m_kind, scheme)
            return ""
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def __m_set_split(self, split: dict[str, float]) -> str:
        """Store how the goals share the points."""
        try:
            return self.__m_store(m_split=split)
        except Exception:
            raise
        finally:
            pass

    def __m_set_curve(self, curve: GoalCurve) -> str:
        """Store the curve of a goal."""
        try:
            return self.__m_store(m_curve=curve)
        except Exception:
            raise
        finally:
            pass

    def __m_set_rewards(self, rewards: GoalRewards) -> str:
        """Store what goals reached at the same time bring."""
        try:
            return self.__m_store(m_rewards=rewards)
        except Exception:
            raise
        finally:
            pass

    def __m_set_number(self, name: str, value: str) -> str:
        """Store a goal of the whole network, or a noise limit of the joined GRU."""
        try:
            number = float(value.strip().replace(",", ".").rstrip("% "))
            if self.m_kind == StudioSettings.WHOLE:
                goals = self.m_scheme(self.m_kind).m_goals
                return self.__m_store(m_goals={**goals, name: number})
            least = self.LEAST_NOISE if name == self.TEACHER[0][0] else 0.0
            if not least <= number <= GoalCurve.FULL:
                return f"It must be from {least:g} to {GoalCurve.FULL:g} %."
            known = {**self.__m_teacher(), name: number / GoalCurve.FULL}
            return "" if self.__m_take(StudioSettings.TEACHER, known) else "It cannot be shown."
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, f"'{value}' is not a number that can be stored.")
        finally:
            pass

    def m_same(self) -> bool:
        """Rate GRUs like the other networks in their stage again."""
        try:
            return self.__m_take(StudioSettings.GRU, None) and self.m_refresh(True)
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
