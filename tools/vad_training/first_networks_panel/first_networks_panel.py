"""Where the user says what the new networks of NEAT look like."""

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.design_row import DesignRow
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.population_design import PopulationDesign
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.torch_module_host import TorchModuleHost


class FirstNetworksPanel:
    """Left the limits of the random networks and the designs, right a slider for the share of
    each. A design takes its share from the random networks; all are 100 % together. Many designs
    are shown on several pages.
    """

    PER_PAGE: int = 7
    REST: str = "rest"
    NEW: PopulationDesign = PopulationDesign()
    LABELS: dict[str, str] = {
        "neurons_least": "Neurons, at least", "neurons_most": "Neurons, at most",
        "links_least": "Connections, at least", "links_most": "Connections, at most"}
    COLOURS: tuple[str, ...] = (T.CYAN, T.WARNING, T.ACCENT)
    HINT: str = ("The networks that a NEAT training from nothing begins with, and the new random "
                 "ones of later rounds. It counts for trainings that begin from now on.")
    SHAPES: str = ("A shape like I-3-4-7-2-O: inputs, four layers with so many neurons, output. "
                   "Beside it the number of connections.")

    def __init__(
        self, parent: Any, read: Callable[[], FirstPopulation],
        store: Callable[[FirstPopulation], Any],
    ) -> None:
        """Build it inside parent; read and store know where the values are kept."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_read: Callable[[], FirstPopulation] = read
            self.__m_store: Callable[[FirstPopulation], Any] = store
            self.__m_shown: Any = None
            self.__m_page: int = 0
            self.m_rows: list[DesignRow] = []
            self.m_sliders: SplitSliders | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            for place in range(2):
                self.m_frame.grid_columnconfigure(place, weight=1, uniform="half")
            self.__m_words(self.m_frame, self.HINT, 11).grid(
                row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
            left = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            left.grid(row=1, column=0, sticky="new", padx=(0, 30))
            left.grid_columnconfigure(0, weight=1)
            self.__m_words(left, "Random networks", 13).grid(row=0, column=0, sticky="ew")
            self.m_sheet: FieldSheet = FieldSheet(left, self.m_type, columns=2)
            self.m_sheet.m_frame.grid(row=1, column=0, sticky="ew", pady=(2, 8))
            self.__m_words(left, "Designs", 13).grid(row=2, column=0, sticky="ew")
            self.__m_words(left, self.SHAPES, 11).grid(row=3, column=0, sticky="ew", pady=(0, 6))
            self.__m_list: Any = self.__m_ui.CTkFrame(left, fg_color="transparent")
            self.__m_list.grid(row=4, column=0, sticky="ew")
            self.__m_list.grid_columnconfigure(0, weight=1)
            foot = self.__m_ui.CTkFrame(left, fg_color="transparent")
            foot.grid(row=5, column=0, sticky="w", pady=(6, 0))
            self.m_add: Any = self.__m_button(foot, "Add a design", self.m_new, 110)
            self.m_back: Any = self.__m_button(foot, "Earlier", lambda: self.m_turn(-1), 70)
            self.m_next: Any = self.__m_button(foot, "More", lambda: self.m_turn(1), 70)
            for place, button in enumerate((self.m_add, self.m_back, self.m_next)):
                button.grid(row=0, column=place, padx=(0, 8))
            self.m_problem: Any = self.__m_words(left, "", 11)
            self.m_problem.configure(text_color=T.WARNING)
            self.m_problem.grid(row=6, column=0, sticky="ew", pady=(4, 0))
            self.__m_right: Any = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            self.__m_right.grid(row=1, column=1, sticky="new")
            self.__m_right.grid_columnconfigure(0, weight=1)
            self.__m_words(self.__m_right, "Share of the new networks", 13).grid(
                row=0, column=0, sticky="ew", pady=(0, 6))
            self.m_show()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FirstNetworksPanel: {exc}") from exc
        finally:
            pass

    def __m_words(self, parent: Any, text: str, size: int) -> Any:
        """Return a title or an explanation."""
        try:
            title = size > 11
            return self.__m_ui.CTkLabel(
                parent, text=text, font=T.s_Font(size, title), anchor="w", justify="left",
                text_color=T.ACCENT_LIGHT if title else T.MUTED, wraplength=0 if title else 540)
        except Exception:
            raise
        finally:
            pass

    def __m_button(self, parent: Any, text: str, command: Callable[[], Any], wide: int) -> Any:
        """Return a button."""
        try:
            return self.__m_ui.CTkButton(
                parent, text=text, command=command, height=28, width=wide, font=T.s_Font(12),
                fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT)
        except Exception:
            raise
        finally:
            pass

    def __m_places(self, first: FirstPopulation) -> range:
        """Return which designs are on the page; one that no longer exists is left."""
        try:
            count = len(first.m_designs)
            self.__m_page = min(self.__m_page, max(0, count - 1) // self.PER_PAGE)
            start = self.__m_page * self.PER_PAGE
            return range(start, min(count, start + self.PER_PAGE))
        except Exception:
            raise
        finally:
            pass

    def m_show(self) -> bool:
        """Show the stored values; lines are made anew only when the designs are others."""
        try:
            first = self.__m_read()
            places, values = self.__m_places(first), first.m_to_dict()
            self.m_sheet.m_show([(name, label, str(values[name]), (), ("", ""))
                                 for name, label in self.LABELS.items()])
            known = [(place, first.m_designs[place].m_name(), first.m_designs[place].m_links)
                     for place in places]
            if known != self.__m_shown:
                self.__m_build(first, places)
                self.__m_shown = known
            pages = max(0, len(first.m_designs) - 1) // self.PER_PAGE
            for button, there in ((self.m_back, self.__m_page > 0),
                                  (self.m_next, self.__m_page < pages)):
                (button.grid if there else button.grid_remove)()
            shares = {str(place): first.m_designs[place].m_share for place in places}
            return self.m_sliders is not None and self.m_sliders.m_show(
                {self.REST: first.m_rest(), **shares})
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_build(self, first: FirstPopulation, places: range) -> bool:
        """Make the lines and sliders of a page; its sliders share what other pages leave."""
        try:
            for row in self.m_rows:
                row.m_frame.destroy()
            self.m_rows = []
            for line, place in enumerate(places):
                row = DesignRow(
                    self.__m_list, str(place + 1), first.m_designs[place],
                    lambda name, value, place=place: not self.m_change(place, name, value),
                    lambda place=place: self.m_remove(place))
                row.m_frame.grid(row=line, column=0, sticky="ew", pady=2)
                self.m_rows.append(row)
            if self.m_sliders is not None:
                self.m_sliders.m_frame.destroy()
            whole = first.m_rest() + sum(first.m_designs[place].m_share for place in places)
            parts = [(self.REST, "Random networks", T.SUCCESS, 0.0, whole)]
            parts += [(str(place), f"{place + 1}  {first.m_designs[place].m_name()} \u00b7 "
                       f"{first.m_designs[place].m_links:,} connections",
                       self.COLOURS[place % len(self.COLOURS)], 0.0, whole) for place in places]
            self.m_sliders = SplitSliders(
                self.__m_right, tuple(parts), whole, 1.0, self.m_split, " %",
                rest=self.REST)
            self.m_sliders.m_frame.grid(row=1, column=0, sticky="ew")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_use(self, make: Callable[[FirstPopulation], FirstPopulation]) -> str:
        """Store what make returns; returns why it is refused, or an empty text."""
        problem = ""
        try:
            self.__m_store(make(self.__m_read()))
            self.m_show()
        except (ValueError, OSError) as exc:
            AppLog.s_Expected(exc, None)
            problem = str(exc)
        finally:
            self.m_problem.configure(text=problem)
        return problem

    def m_type(self, name: str, value: str) -> str:
        """Take a limit of the random networks."""
        try:
            if not value.strip().isdigit():
                return f"'{value}' is not a whole number."
            change: dict[str, Any] = {f"m_{name}": int(value)}
            return self.__m_use(lambda first: replace(first, **change))
        except Exception:
            raise
        finally:
            pass

    def m_change(self, place: int, name: str, value: str) -> str:
        """Take the shape or the number of connections of a design."""
        try:
            def Changed(first: FirstPopulation) -> FirstPopulation:
                """Return them with this design changed."""
                designs = list(first.m_designs)
                if name == "layers":
                    layers = PopulationDesign.s_Layers(value)
                    links = max(designs[place].m_links, PopulationDesign.s_Least(layers))
                    designs[place] = replace(designs[place], m_layers=layers, m_links=links)
                elif value.strip().isdigit():
                    designs[place] = replace(designs[place], m_links=int(value))
                else:
                    raise ValueError(f"'{value}' is not a whole number.")
                return replace(first, m_designs=tuple(designs))

            return self.__m_use(Changed)
        except Exception:
            raise
        finally:
            pass

    def m_new(self) -> bool:
        """Add a design; its share comes from the random networks."""
        try:
            count = len(self.__m_read().m_designs)
            self.__m_page = count // self.PER_PAGE
            return not self.__m_use(lambda first: replace(first, m_designs=(
                *first.m_designs, replace(self.NEW, m_share=min(
                    self.NEW.m_share, max(0.0, first.m_rest()))))))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_remove(self, place: int) -> bool:
        """Remove a design; its share goes to the random networks."""
        try:
            return not self.__m_use(lambda first: replace(first, m_designs=(
                *first.m_designs[:place], *first.m_designs[place + 1 :])))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_turn(self, pages: int) -> bool:
        """Show other designs."""
        try:
            self.__m_page = max(0, self.__m_page + pages)
            return self.m_show()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_split(self, shares: dict[str, float]) -> str:
        """Take the shares of the sliders; those of other pages stay."""
        try:
            return self.__m_use(lambda first: replace(first, m_designs=tuple(
                replace(design, m_share=shares.get(str(place), design.m_share))
                for place, design in enumerate(first.m_designs))))
        except Exception:
            raise
        finally:
            pass
