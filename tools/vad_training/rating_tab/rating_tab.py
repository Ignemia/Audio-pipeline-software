"""Set what counts as a good network, and see at once how the known networks would rank."""

from collections.abc import Callable
from pathlib import Path
from tkinter import ttk
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.value_slider import ValueSlider
from tools.vad_training.window_memory import WindowMemory


class RatingTab:
    """Nothing changes before Save. New runs use the saved rule; started runs keep theirs until
    the rule is applied to them. Unsaved changes are remembered.
    """

    DRAFT: str = "rating_draft"
    PERCENT: tuple[str, ...] = (
        "accept_error", "accept_kinds", "free_whisper", "survive_whisper", "free_singing",
        "survive_singing", "resonance_bonus",
    )

    def __init__(
        self, parent: Any, store: EvolutionRunStore, on_saved: Callable[[str], Any],
        memory: WindowMemory,
    ) -> None:
        """Build rule, acceptance limits and the live ranking."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_on_saved: Callable[[str], Any] = on_saved
            self.__m_rule: TrainingRating = TrainingRating.s_Load(store.m_root)
            self.__m_memory: WindowMemory = memory
            draft = memory.m_get(self.DRAFT)
            if isinstance(draft, dict):
                self.__m_rule.m_from_dict(draft)
            self.__m_sliders: dict[str, ValueSlider] = {}
            self.__m_rows: list[dict[str, Any]] = []
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            side = self.__m_ui.CTkScrollableFrame(
                self.m_frame, width=400, fg_color="transparent", scrollbar_button_color=T.APP
            )
            side.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            side.grid_columnconfigure(0, weight=1)
            self.__m_build_rule(side)
            self.__m_build_ranking()
            self.__m_fill()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RatingTab: {exc}") from exc
        finally:
            pass

    def __m_card(self, side: Any, title: str, text: str) -> Any:
        """Create a titled card with an explanation; returns the area for its fields."""
        try:
            card = self.__m_ui.CTkFrame(
                side, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
            card.pack(fill="x", pady=(0, 12))
            self.__m_ui.CTkLabel(
                card, text=title, font=T.s_Font(13, True), text_color=T.TEXT
            ).pack(anchor="w", padx=14, pady=(10, 0))
            self.__m_ui.CTkLabel(
                card, text=text, font=T.s_Font(11), text_color=T.MUTED, justify="left",
                anchor="w", wraplength=360,
            ).pack(fill="x", padx=14, pady=(0, 6))
            area = self.__m_ui.CTkFrame(card, fg_color="transparent")
            area.pack(fill="x", padx=14, pady=(0, 8))
            return area
        except Exception:
            raise
        finally:
            pass

    def __m_slider(self, area: Any, key: str, title: str, low: float, high: float) -> bool:
        """Add one slider bound to a value of the rule."""
        try:
            slider = ValueSlider(area, title, low, high, lambda _: self.__m_changed(), live=True)
            slider.m_frame.pack(fill="x")
            self.__m_sliders[key] = slider
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_rule(self, side: Any) -> bool:
        """The importance sliders, the limits and the buttons."""
        try:
            main = self.__m_card(
                side, "What earns the rating",
                "Each part counts with its importance, and none can hide a bad other one. "
                "Opening for voices only: noise must not rank above speech, whispers or singing. "
                "Telling whispers and singing from noise are parts of their own: a network that "
                "is always open drops none, but earns nothing here. The right kind: speech, "
                "whisper and singing are called what they are. The two penalties for noise steer "
                "the training only, not the ranking: one for a scene without a voice that opens "
                "at all, one for the share of noise let through.",
            )
            self.__m_slider(
                main, "speech_power", "Importance of opening for voices only", 1.0, 10.0
            )
            self.__m_slider(
                main, "whisper_power", "Importance of telling whispers from noise", 0.0, 10.0
            )
            self.__m_slider(
                main, "singing_power", "Importance of telling singing from noise", 0.0, 10.0
            )
            self.__m_slider(main, "kinds_power", "Importance of the right kind", 0.0, 10.0)
            self.__m_slider(
                main, "opening_penalty", "Penalty for opening on noise at all", 0.0, 1.0
            )
            self.__m_slider(
                main, "open_time_penalty", "Penalty for time open on noise", 0.0, 10.0
            )
            lost = self.__m_card(
                side, "Dropped whispers and singing",
                "A whisper or a sung phrase is dropped as noise when less than half of it is "
                "heard. This cuts the whole rating: nothing up to the first share, then more and "
                "more, and all of it at the most a network survives.",
            )
            for key, title in (
                ("free_whisper", "Dropped whispers that cost nothing, %"),
                ("survive_whisper", "Most dropped whispers a network survives, %"),
                ("free_singing", "Dropped singing that costs nothing, %"),
                ("survive_singing", "Most dropped singing a network survives, %"),
            ):
                low, high = TrainingRating.LIMITS[key]
                self.__m_slider(lost, key, title, 100.0 * low, 100.0 * high)
            bands = self.__m_card(
                side, "Resonance: a reward only",
                "Bands better than those of an average voice (50) add to the rating, at 100 the "
                "whole reward. Worse ones cost nothing, and networks are not trained for them. "
                "Placement: is the band in the right spot? Width: is it as wide as it should be? "
                "A formant with importance 0 does not count at all.",
            )
            self.__m_slider(bands, "resonance_bonus", "Reward at most, %", 0.0, 20.0)
            self.__m_slider(bands, "placement_share", "Width (0) or placement (1)", 0.0, 1.0)
            for number in range(1, TrainingRating.FORMANTS + 1):
                self.__m_slider(bands, f"formant{number}", f"Importance of F{number}", 0.0, 2.0)
            size = self.__m_card(
                side, "Size of NEAT and HYBRID networks",
                "Inside the goldilocks zone a size costs nothing. In the acceptable zone around "
                "it the cost rises slowly, up to the small penalty at its edge. Outside that it "
                "rises very steeply: at 2, a network half again as large as acceptable loses "
                "everything. The size of a GRU is a setting and is not rated.",
            )
            for key, title in (
                ("neurons_goldilocks_min", "Neurons: goldilocks from"),
                ("neurons_goldilocks_max", "Neurons: goldilocks up to"),
                ("neurons_acceptable_min", "Neurons: acceptable from"),
                ("neurons_acceptable_max", "Neurons: acceptable up to"),
                ("links_goldilocks_min", "Connections: goldilocks from"),
                ("links_goldilocks_max", "Connections: goldilocks up to"),
                ("links_acceptable_min", "Connections: acceptable from"),
                ("links_acceptable_max", "Connections: acceptable up to"),
                ("small_penalty", "Neurons: small penalty, at the acceptable edge"),
                ("steep_penalty", "Neurons: steep penalty, outside acceptable"),
                ("links_small_penalty", "Connections: small penalty, at the edge"),
                ("links_steep_penalty", "Connections: steep penalty, outside"),
            ):
                self.__m_slider(size, key, title, *TrainingRating.LIMITS[key])
            limits = self.__m_card(
                side, "Acceptance", "A network that passes both tests is accepted; nothing else "
                "can prevent it. Opening error: how often a moment of noise ranks above one of a "
                "voice. The right kind is asked of speech, whispers and singing one by one."
            )
            self.__m_slider(limits, "accept_error", "Opening error below, %", 0.0, 50.0)
            self.__m_slider(limits, "accept_kinds", "Right kind at least, %", 50.0, 100.0)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_ranking(self) -> bool:
        """The formula in words, the ranking and the save buttons."""
        try:
            panel = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            panel.grid(row=0, column=1, sticky="nsew")
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(2, weight=1)
            head = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(12, 0))
            head.grid_columnconfigure(0, weight=1)
            self.__m_ui.CTkLabel(
                head, text="How your networks rank with these settings", font=T.s_Font(16, True),
                text_color=T.TEXT, anchor="w",
            ).grid(row=0, column=0, sticky="w")
            look = {"height": 32, "corner_radius": 8, "font": T.s_Font(12)}
            self.__m_reset: Any = self.__m_ui.CTkButton(
                head, text="Standard values", command=self.__m_press_reset, width=120,
                fg_color=T.RAISED, hover_color=T.BORDER, **look,
            )
            self.__m_save: Any = self.__m_ui.CTkButton(
                head, text="Save for new runs", command=self.__m_press_save, width=140,
                fg_color=T.ACCENT, hover_color=T.ACCENT_LIGHT, **look,
            )
            self.__m_all: Any = self.__m_ui.CTkButton(
                head, text="Apply to started runs", command=self.__m_press_all, width=150,
                fg_color=T.RAISED, hover_color=T.BORDER, **look,
            )
            self.__m_all.grid(row=0, column=3, padx=(8, 0))
            self.__m_reset.grid(row=0, column=1, padx=8)
            self.__m_save.grid(row=0, column=2)
            self.__m_note: Any = self.__m_ui.CTkLabel(
                panel, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w"
            )
            self.__m_note.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 8))
            columns = (("place", "", 36), ("name", "Network", 210), ("rating", "Rating", 60),
                       ("error", "Opening error", 96), ("speech", "Speech", 60),
                       ("whisper", "Whisper", 64), ("singing", "Singing", 60),
                       ("noise", "Noise", 54), ("lost", "Whispers / singing dropped", 176),
                       ("resonance", "Resonance", 78), ("size", "Neurons / links", 100),
                       ("result", "Accepted", 220))
            self.__m_table: Any = ttk.Treeview(
                panel, columns=[name for name, _, _ in columns], show="headings",
                style="Monitor.Treeview", selectmode="none",
            )
            for name, title, width in columns:
                self.__m_table.heading(name, text=title, anchor="w")
                self.__m_table.column(name, width=width, anchor="w", stretch=name == "result")
            self.__m_table.tag_configure("good", foreground=T.SUCCESS)
            bar = self.__m_ui.CTkScrollbar(panel, command=self.__m_table.yview)
            self.__m_table.configure(yscrollcommand=bar.set)
            self.__m_table.grid(row=2, column=0, sticky="nsew", padx=(16, 0), pady=(0, 14))
            bar.grid(row=2, column=1, sticky="ns", padx=(0, 6), pady=(0, 14))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_fill(self) -> bool:
        """Put the rule's values on the sliders."""
        try:
            for name, value in self.__m_rule.m_to_dict().items():
                if name == "formant_weights":
                    for number, weight in enumerate(value, 1):
                        self.__m_sliders[f"formant{number}"].m_set(weight)
                else:
                    self.__m_sliders[name].m_set(100.0 * value if name in self.PERCENT else value)
            return self.__m_rank()
        except Exception:
            return False
        finally:
            pass

    def __m_changed(self) -> bool:
        """A slider moved: rank again with the new values."""
        try:
            values: dict[str, Any] = {k: s.m_get() for k, s in self.__m_sliders.items()}
            for name in self.PERCENT:
                values[name] /= 100.0
            weights = [values[f"formant{n}"] for n in range(1, TrainingRating.FORMANTS + 1)]
            if sum(weights) <= 0.0:
                self.__m_note.configure(
                    text="At least one formant must count.", text_color=T.WARNING
                )
                return False
            self.__m_rule.m_from_dict({**values, "formant_weights": weights})
            return self.__m_rank()
        except Exception:
            return False
        finally:
            pass

    def m_refresh(self, rows: list[dict[str, Any]]) -> bool:
        """Take over new results; a GRU has a rule of its own and is not ranked here."""
        try:
            self.__m_rows = [row for row in rows
                             if row["facts"] and not TeacherRating.s_Is(row["spec"])]
            return self.__m_rank()
        except Exception:
            return False
        finally:
            pass

    def __m_rank(self) -> bool:
        """Sort every measured network by the rule on screen."""
        try:
            rule, table = self.__m_rule, self.__m_table
            rated = sorted(
                ((rule.m_rate(row["facts"]), row["name"], row["facts"]) for row in self.__m_rows),
                key=lambda entry: -entry[0],
            )
            table.delete(*table.get_children())
            for place, (rating, name, facts) in enumerate(rated, 1):
                problems = rule.m_problems(facts)
                links = facts.get("links")
                told = [self.s_Share(share) for share in facts.get("kinds") or [None] * 3]
                lost = " / ".join(self.s_Share(facts.get(key)) for key in ("whisper", "singing"))
                table.insert(
                    "", "end", tags=() if problems else ("good",),
                    values=(place, name, f"{100 * rating:.1f}",
                            f"{100 * (1.0 - rule.s_Opening(facts)):.1f} %", *told,
                            self.s_Share(facts.get("noise")), lost,
                            f"{100 * rule.m_resonance(facts):.1f}",
                            "" if links is None else f"{facts['neurons']} / {links:,}",
                            ", ".join(problems) or "yes"),
                )
            saved = TrainingRating.s_Load(self.__m_store.m_root).m_to_dict()
            same = saved == rule.m_to_dict()
            self.__m_memory.m_set(self.DRAFT, None if same else rule.m_to_dict())
            old = 0 if not same else self.__m_count_old(saved)
            self.__m_note.configure(
                text="Not saved yet. Save to use this rule for new runs." if not same
                else f"Saved. {old} started run(s) still use an earlier rule." if old
                else "Saved. Every run of this round uses this rule.",
                text_color=T.WARNING if not same or old else T.SUCCESS,
            )
            self.__m_save.configure(
                state="disabled" if same else "normal", fg_color=T.RAISED if same else T.ACCENT
            )
            self.__m_all.configure(state="normal" if same and old else "disabled")
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Share(share: float | None) -> str:
        """Return a share in percent; a dash when it was not tested."""
        try:
            return "-" if share is None else f"{share:.0%}"
        except (TypeError, ValueError):
            return "-"
        finally:
            pass

    def __m_started(self) -> list[dict[str, Any]]:
        """Return the runs of the current round that have begun."""
        try:
            return [
                row for _, group in self.__m_store.m_read_phases() for row in group
                if "kind" in row["spec"] and row["state"] != "waiting"
            ]
        except Exception:
            return []
        finally:
            pass

    def __m_count_old(self, saved: dict[str, Any]) -> int:
        """Return how many started runs were not trained with the saved rule."""
        try:
            return sum(
                1 for row in self.__m_started()
                if TrainingRating.s_Load(Path(row["folder"])).m_to_dict() != saved
            )
        except Exception:
            return 0
        finally:
            pass

    def __m_press_all(self) -> bool:
        """NEAT runs change over and keep their networks; GRU and HYBRID train again."""
        try:
            saved = TrainingRating.s_Load(self.__m_store.m_root)
            again = 0
            for row in self.__m_started():
                folder = Path(row["folder"])
                if TrainingRating.s_Load(folder).m_to_dict() == saved.m_to_dict():
                    continue
                link = EvolutionRunFolder(folder)
                if row["spec"]["kind"] == "neat":
                    saved.m_save(folder)
                    if row["state"] in ("running", "paused"):
                        link.m_send_command(link.RATING, saved.m_to_dict())
                    continue
                again += 1
                if row["state"] in ("running", "paused"):
                    link.m_send_command(link.AGAIN)
                else:
                    link.m_write_status(state="again")
            text = f" {again} GRU/HYBRID run(s) train again with it." if again else ""
            self.__m_on_saved("NEAT runs change to this rule and keep their networks." + text)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_press_reset(self) -> bool:
        """Show the standard rule; it still has to be saved."""
        try:
            self.__m_rule = TrainingRating()
            return self.__m_fill()
        except Exception:
            return False
        finally:
            pass

    def __m_press_save(self) -> bool:
        """Store the rule for every run started from now on."""
        try:
            done = self.__m_rule.m_save(self.__m_store.m_root)
            self.__m_on_saved(
                "Saved. New runs use this rule; runs already started keep theirs." if done
                else "The rule could not be saved."
            )
            return self.__m_rank()
        except Exception:
            return False
        finally:
            pass
