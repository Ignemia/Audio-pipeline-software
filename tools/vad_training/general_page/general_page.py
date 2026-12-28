"""The page "General and data" of the specialists' application: what holds for every program."""

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.first_networks_panel import FirstNetworksPanel
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.method_groups import MethodGroups
from tools.vad_training.mix_table import MixTable
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.rating_panel import RatingPanel
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_settings import TrainingSettings


class GeneralPage:
    """Four tabs, so that nothing has to scroll: how networks get their points, the scenes they
    train with, the numbers of every method, and the graphics card with the runners. Numbers of
    the methods and scenes count from the next round on.
    """

    EVALUATION: str = "Evaluation"
    DATA: str = "Training data"
    METHODS: str = "Methods"
    RUNNERS: str = "Card and runners"
    FIRST: str = "New networks"
    TABS: tuple[str, ...] = (EVALUATION, DATA, METHODS, FIRST, RUNNERS)
    PARTS: tuple[str, ...] = MethodGroups.PAGES
    COLUMNS: int = 3  # of the numbers of a method

    CARD: tuple[tuple[str, str], ...] = (
        (RoundClock.CARD, "Uses at most, % of the graphics card"),
        (RoundClock.NEEDS_NEAT, "A NEAT training needs, MB"),
        (RoundClock.NEEDS_HYBRID, "A HYBRID training needs, MB"),
        (RoundClock.NEEDS_GRU, "A GRU training needs, MB"),
    )
    COPY: tuple[tuple[str, str], ...] = (
        (RoundClock.VERSIONS, "Smaller versions to try"),
        (RoundClock.SCREEN, "Time for trying them, %"),
        (RoundClock.FINALISTS, "Versions trained to the end"),
        (RoundClock.NEURONS_MIN, "Fewest neurons"), (RoundClock.NEURONS_MAX, "Most neurons"),
        (RoundClock.LINKS_MIN, "Fewest connections"), (RoundClock.LINKS_MAX, "Most connections"),
    )
    KINDS: dict[str, str] = {"NEAT": "neat", "HYBRID": "hybrid", "GRU": "gru"}
    NOT_SHOWN: tuple[str, ...] = ("minutes", "seeds", "networks", "units_2", "units_3", "layers")
    START: str = "New random networks, %"
    PRIORITY: tuple[tuple[str, str, str], ...] = (
        ("speech", "Speech", T.CYAN), ("whisper", "Whisper", T.ACCENT),
        ("singing", "Singing", T.WARNING), ("noise", "Noise", T.SUCCESS),
    )
    PRIORITY_HINT: str = (
        "Twice the priority: twice as many rounds when networks wait for a runner, and more of "
        "the graphics card while it is busy. At 0 % a sound waits until the others are done."
    )
    CHILDREN: tuple[tuple[str, str, str], ...] = (  # of a HYBRID generation
        ("simpler", "Get simpler", T.SUCCESS), ("larger", "Grow", T.WARNING),
        ("same", "Only change values", T.ACCENT),
    )
    MIX_HINT: str = (
        "What a network trains with, by the voice a scene has first. More scenes of a kind than "
        "were prepared: those are used several times. The scenes that judge the networks never "
        "change, so results stay comparable."
    )

    def __init__(
        self, parent: Any, special: SpecialistRound, data_dir: Path, scale: float,
        on_message: Callable[[str], Any], on_change: Callable[[], Any],
    ) -> None:
        """Build the page; on_change is called when training has another evaluation now."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            root = special.m_root
            self.__m_round: SpecialistRound = special
            self.__m_on_change: Callable[[], Any] = on_change
            self.__m_root: Path = root
            self.__m_scenes: Path = Path(data_dir) / "features"
            self.__m_on_message: Callable[[str], Any] = on_message
            self.m_settings: StudioSettings = StudioSettings(root)
            self.__m_clock: RoundClock = RoundClock(EvolutionRunStore(root))
            self.__m_kind: str = next(iter(self.KINDS))
            self.__m_part: str = self.PARTS[0]
            self.__m_found: dict[str, Any] = {}
            self.__m_looking: threading.Thread | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_tabs: Any = self.__m_choose(self.m_frame, self.TABS, self.m_show_tab)
            self.__m_tabs.grid(row=0, column=0, sticky="w", pady=(0, 8))
            self.m_tabs: dict[str, Any] = {name: self.__m_panel() for name in self.TABS}
            self.__m_build_card()
            self.__m_build_methods()
            self.__m_build_scenes()
            self.__m_build_rating(scale)
            self.m_first: FirstNetworksPanel = FirstNetworksPanel(
                self.m_tabs[self.FIRST], self.m_settings.m_first,
                lambda first: self.m_settings.m_set(StudioSettings.FIRST, first.m_to_dict()))
            self.m_tabs[self.FIRST].grid_columnconfigure(0, weight=1)
            self.m_first.m_frame.grid(row=0, column=0, sticky="new", padx=14, pady=12)
            self.m_show_tab(self.EVALUATION)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GeneralPage: {exc}") from exc
        finally:
            pass

    def __m_choose(self, parent: Any, values: tuple[str, ...], command: Callable[..., Any]) -> Any:
        """Return a row of buttons of which one is picked."""
        try:
            return self.__m_ui.CTkSegmentedButton(
                parent, values=list(values), command=command, font=T.s_Font(12),
                fg_color=T.RAISED, selected_color=T.ACCENT, unselected_color=T.RAISED,
                selected_hover_color=T.ACCENT_LIGHT,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_panel(self) -> Any:
        """Return the card of a tab."""
        try:
            return self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
        except Exception:
            raise
        finally:
            pass

    def m_show_tab(self, name: str) -> bool:
        """Show one tab."""
        try:
            for title, panel in self.m_tabs.items():
                if title == name:
                    panel.grid(row=1, column=0, sticky="nsew")
                else:
                    panel.grid_remove()
            self.__m_tabs.set(name)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_words(self, panel: Any, line: int, text: str, title: bool = False) -> Any:
        """Put a title or an explanation into a card."""
        try:
            label = self.__m_ui.CTkLabel(
                panel, text=text, font=T.s_Font(15 if title else 11, title), anchor="w",
                text_color=T.TEXT if title else T.MUTED, justify="left", wraplength=300,
            )
            label.grid(row=line, column=0, sticky="ew", padx=10, pady=(8 if title else 0, 4))
            return label
        except Exception:
            raise
        finally:
            pass

    def __m_build_card(self) -> bool:
        """Beside each other: card and networks, priorities, and copies of GRUs."""
        try:
            whole, columns = self.m_tabs[self.RUNNERS], []
            for place in range(3):
                whole.grid_columnconfigure(place, weight=1, uniform="part")
                column = self.__m_ui.CTkFrame(whole, fg_color="transparent")
                column.grid(row=0, column=place, sticky="new", padx=10, pady=10)
                column.grid_columnconfigure(0, weight=1)
                columns.append(column)
            panel, runners, copies = columns
            self.__m_words(panel, 0, "Graphics card", True)
            self.m_card: FieldSheet = FieldSheet(panel, self.__m_set_clock)
            self.m_card.m_frame.grid(row=1, column=0, sticky="ew", padx=10)
            self.__m_words(panel, 2, "Networks", True)
            self.m_keep: Any = self.__m_ui.CTkSwitch(
                panel, text="Keep every network for the models viewer", font=T.s_Font(12),
                progress_color=T.ACCENT, command=self.m_change_keep,
            )
            if self.m_settings.m_get(StudioSettings.KEEP):
                self.m_keep.select()
            self.m_keep.grid(row=3, column=0, sticky="w", padx=10)
            self.__m_disk: Any = self.__m_words(panel, 4, "")
            self.__m_words(runners, 0, "Priority of the runners", True)
            self.__m_words(runners, 1, self.PRIORITY_HINT)
            self.m_priority: SplitSliders = SplitSliders(
                runners, tuple((*part, 0.0, StepGoals.MOST) for part in self.PRIORITY),
                StepGoals.MOST, 1.0, self.__m_set_priority, " %",
            )
            self.m_priority.m_frame.grid(row=2, column=0, sticky="ew", padx=10)
            self.__m_words(copies, 0, "The small copy of every GRU", True)
            self.m_copy: FieldSheet = FieldSheet(copies, self.__m_set_clock)
            self.m_copy.m_frame.grid(row=1, column=0, sticky="ew", padx=10)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_methods(self) -> bool:
        """Every number of the picked method, in two parts, sorted into groups."""
        try:
            panel = self.m_tabs[self.METHODS]
            panel.grid_columnconfigure(1, weight=1)
            self.__m_choice: Any = self.__m_choose(panel, tuple(self.KINDS), self.m_method)
            self.__m_choice.set(self.__m_kind)
            self.__m_choice.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))
            self.__m_parts: Any = self.__m_choose(panel, self.PARTS, self.m_part)
            self.__m_parts.set(self.__m_part)
            self.__m_parts.grid(row=0, column=1, sticky="w", padx=14, pady=(12, 4))
            self.__m_ui.CTkLabel(
                panel, text="For all sounds. Minutes and goals are set per stage; the other window "
                "has its own numbers.", font=T.s_Font(11), text_color=T.MUTED, anchor="w",
            ).grid(row=1, column=0, columnspan=2, sticky="ew", padx=14, pady=(0, 6))
            self.m_split_card: Any = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            self.m_split_card.grid_columnconfigure(0, weight=1)
            self.m_split_card.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4)
            self.__m_words(self.m_split_card, 0, "Children of a generation", True)
            self.m_children: SplitSliders = SplitSliders(
                self.m_split_card, tuple((*part, 0.0, StepGoals.MOST) for part in self.CHILDREN),
                StepGoals.MOST, 1.0, self.__m_set_children, " %",
            )
            self.m_children.m_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
            self.m_methods: FieldSheet = FieldSheet(
                panel, self.__m_set_method, columns=self.COLUMNS)
            self.m_methods.m_frame.grid(row=3, column=0, columnspan=2, sticky="ew", padx=14)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_scenes(self) -> bool:
        """The composition of the training data."""
        try:
            panel = self.m_tabs[self.DATA]
            words = self.__m_words(panel, 0, self.MIX_HINT)
            words.configure(wraplength=1100)
            words.grid(pady=(12, 4))
            self.__m_prepared: Any = self.__m_words(panel, 1, "Counting the prepared scenes ...")
            self.__m_prepared.configure(wraplength=1000)
            self.m_mixes: MixTable = MixTable(panel, self.m_settings, self.__m_on_message)
            self.m_mixes.m_frame.grid(row=2, column=0, sticky="w", padx=14, pady=(4, 10))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_rating(self, scale: float) -> bool:
        """How networks get their points."""
        try:
            panel = self.m_tabs[self.EVALUATION]
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(0, weight=1)
            self.m_rating: RatingPanel = RatingPanel(
                panel, self.m_settings, self.__m_round.m_is_active, self.__m_on_change, scale,
                self.__m_sizes)
            self.m_rating.m_frame.grid(row=0, column=0, sticky="nsew", padx=14, pady=12)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_sizes(self) -> dict[str, tuple[float, float]]:
        """Return neurons and connections of the newest network of every sound, by its title."""
        try:
            found: dict[str, tuple[float, float]] = {}
            for steps in self.__m_round.m_rows():
                for column, row in steps.items():
                    size = row["facts"].get("neurons"), row["facts"].get("links")
                    if column in TrainingProgram.SOUNDS and None not in size:
                        place = TrainingProgram.COLUMNS.index(column)
                        found[TrainingProgram.TITLES[place]] = size
            return found
        except (AttributeError, KeyError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def __m_set_start(self, name: str, value: str) -> str:
        """Store how much of a NEAT round's first networks is random."""
        try:
            share = float(value.strip().replace(",", "."))
            if not 0.0 <= share <= StudioSettings.MOST_RANDOM:
                return f"It must be from 0 to {StudioSettings.MOST_RANDOM:g} %."
            self.m_settings.m_set(name, share)
            return ""
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, f"'{value}' is not a number that can be stored.")
        finally:
            pass

    def __m_set_priority(self, shares: dict[str, float]) -> str:
        """Store who goes before whom; it counts at once."""
        try:
            GpuPriority(self.__m_root).m_set_shares(shares)
            return ""
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def __m_set_children(self, shares: dict[str, float]) -> str:
        """Store what the children of a HYBRID generation do."""
        try:
            plan = TrainingSettings.s_Load(self.__m_root, "hybrid")
            plan.m_change({name: shares[name] for name in ("simpler", "larger")})
            return "" if plan.m_save(self.__m_root) else "The settings file cannot be written."
        except (KeyError, ValueError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def __m_show_splits(self, kind: str, plan: TrainingSettings) -> bool:
        """Show the priorities, the points, and the children of HYBRID."""
        try:
            self.m_priority.m_show(GpuPriority(self.__m_root).m_shares())
            self.m_rating.m_refresh()
            if kind != "hybrid" or self.__m_part != self.PARTS[0]:
                self.m_split_card.grid_remove()
                return False
            self.m_split_card.grid()
            shares = {name: float(plan.m_get(name)) for name in ("simpler", "larger")}
            return self.m_children.m_show(
                {**shares, "same": max(0.0, StepGoals.MOST - sum(shares.values()))})
        except Exception:
            raise
        finally:
            pass

    def __m_set_clock(self, name: str, value: str) -> str:
        """Store a number of the card or of the copies."""
        try:
            self.__m_clock.m_set({name: value.strip().replace(",", ".")})
            self.m_refresh()
            return ""
        except (ValueError, OSError) as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def __m_set_method(self, name: str, value: str) -> str:
        """Store a number of a method."""
        try:
            if name == StudioSettings.RANDOM:
                return self.__m_set_start(name, value)
            kind = self.KINDS[self.__m_kind]
            plan = TrainingSettings.s_Load(self.__m_root, kind)
            plan.m_change({name: value.strip().replace(",", ".")})
            if not plan.m_save(self.__m_root):
                return "The settings file cannot be written."
            self.m_refresh()
            return ""
        except ValueError as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def m_method(self, name: str) -> bool:
        """Show the numbers of another method."""
        try:
            self.__m_kind = name
            self.__m_choice.set(name)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_part(self, name: str) -> bool:
        """Show the other part of a method's numbers."""
        try:
            self.__m_part = name
            self.__m_parts.set(name)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_change_keep(self) -> bool:
        """The switch was used."""
        try:
            return self.m_settings.m_set(StudioSettings.KEEP, bool(self.m_keep.get()))
        except (OSError, ValueError) as exc:
            AppLog.s_Expected(exc, None)
            self.__m_on_message(f"This cannot be stored: {exc}")
            return False
        finally:
            pass

    def m_restore(self) -> bool:
        """Show values that were not set on this page but put back."""
        try:
            (self.m_keep.select if self.m_settings.m_get(StudioSettings.KEEP)
             else self.m_keep.deselect)()
            self.m_rating.m_refresh(True)
            self.m_first.m_show()
            return self.m_mixes.m_show() and self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_look(self) -> bool:
        """Count scenes and disk use; takes seconds, so it works in the background."""
        try:
            path = FormantFeatureStore(self.__m_scenes).m_path("train")
            if path.is_file():
                with np.load(path) as stored:
                    kinds = SceneMix.s_Kinds(stored["labels"])
                self.__m_found["counts"] = np.bincount(kinds, minlength=4)[:4]
            else:
                self.__m_found["counts"] = np.zeros(4, dtype=np.int64)
            self.__m_found["bytes"] = sum(
                file.stat().st_size for file in self.__m_root.rglob("*") if file.is_file()
            )
            return True
        except (OSError, ValueError, KeyError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def __m_tell(self) -> bool:
        """Show what the background found."""
        try:
            counts, used = self.__m_found.get("counts"), self.__m_found.get("bytes")
            if counts is not None:
                total = int(counts.sum())
                shares = tuple(100.0 * float(count) / max(1, total) for count in counts)
                names = [name.lower() for name, _ in MixTable.KINDS]
                text = ", ".join(f"{share:.0f} % {name}" for share, name in
                                 zip(shares, names, strict=True))
                self.__m_prepared.configure(
                    text=f"Prepared are {total:,} scenes: {text}." if total
                    else "No scenes were prepared yet."
                )
                self.m_mixes.m_prepared(shares)
            if used is not None:
                self.__m_disk.configure(text=(
                    f"All trainings of the specialists take {used / 1e9:.1f} GB on the disk. "
                    "Without it only parents and the best networks stay."
                ))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the stored values."""
        try:
            if self.__m_looking is None:
                self.__m_looking = threading.Thread(target=self.__m_look, daemon=True)
                self.__m_looking.start()
            self.__m_tell()
            plain, clock = ("", ""), self.__m_clock.m_get()
            for sheet, names in ((self.m_card, self.CARD), (self.m_copy, self.COPY)):
                sheet.m_show([(name, label, f"{clock[name]:.10g}", (), plain)
                              for name, label in names])
            kind = self.KINDS[self.__m_kind]
            plan = TrainingSettings.s_Load(self.__m_root, kind)
            self.__m_show_splits(kind, plan)
            lines = {
                name: (name, MethodGroups.s_Short(title),
                       np.format_float_positional(plan.m_get(name), trim="-"), (), plain)
                for name, title, *_ in TrainingSettings.SPECS[kind] if name not in self.NOT_SHOWN
                and name not in self.m_children.m_cells
                and not (name == "generations" and kind != "gru")
            }
            if kind == "neat":
                name = StudioSettings.RANDOM
                lines[name] = (name, self.START, f"{self.m_settings.m_get(name):g}", (), plain)
            fields: list[tuple[Any, ...]] = []
            for title, names in MethodGroups.s_Sort(kind, self.__m_part, list(lines)):
                fields += [(f"{FieldSheet.HEAD}{title}", title, "", (), plain),
                           *(lines[name] for name in names)]
            return self.m_methods.m_show(fields)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
