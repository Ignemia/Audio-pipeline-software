"""Where the user sets what every neuron costs, and sees that on three networks."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.example_networks import ExampleNetworks
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.torch_module_host import TorchModuleHost


class PricePanel:
    """Above three networks with their price and what each translation makes of it; below the
    numbers.
    """

    HEIGHT: int = 136  # of a drawing
    COLUMNS: int = 4
    MOST: float = 99.0  # percent of the points; the rest keeps networks in order
    TRANSLATION: str = "translation"
    NAMES: dict[str, str] = {
        "even": "In proportion", "gentle": "Gentle, then hard", "harsh": "Hard, then gentle"}
    KINDS: dict[str, str] = {
        "inputs": "Connections to inputs", "neurons": "Connections to neurons",
        "outputs": "Connections to outputs"}
    EDGES: dict[str, str] = {
        "least": "At least", "free": "Goldilocks zone up to", "more": "Zone above it up to"}
    PRICES: tuple[tuple[str, str], ...] = (
        ("#prices", "Prices"),
        ("exist", "A neuron with nothing wrong"),
        ("missing", "Every missing connection"),
        ("more", "At the end of the zone above"),
        ("growth", "Growth beyond it, % each"),
        ("#itself", "Connection to itself"),
        ("self_step", "Every 5 ms"),
        ("self_growth", "Growth above 20 ms, %"),
        ("#points", "From price to points"),
        ("runner", "Price 10 costs in the stage, %"),
        ("total", "Price 10 costs in total, %"),
        (TRANSLATION, "Translation"),
    )

    def __init__(
        self, parent: Any, on_change: Callable[[NeuronPrice], str], scale: float
    ) -> None:
        """Build it; on_change returns why a price is refused, or an empty text."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[NeuronPrice], str] = on_change
            self.__m_price: NeuronPrice = NeuronPrice()
            self.__m_drawn: Any = None
            self.m_cards: dict[str, tuple[Any, NetworkCanvas, Any]] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            titles = (ExampleNetworks.SMALL, ExampleNetworks.IDEAL, ExampleNetworks.HUGE)
            for place, title in enumerate(titles):
                self.m_frame.grid_columnconfigure(place, weight=1, uniform="card")
                card = ui.CTkFrame(self.m_frame, fg_color=T.RAISED, corner_radius=8)
                card.grid(row=0, column=place, sticky="ew", padx=(8 * bool(place), 0))
                card.grid_columnconfigure(0, weight=1)
                head, words = (ui.CTkLabel(
                    card, text="", font=T.s_Font(size, size > 11), text_color=colour, anchor="w",
                    justify="left") for size, colour in ((12, T.TEXT), (11, T.MUTED)))
                canvas = NetworkCanvas(card, scale)
                canvas.m_widget.configure(height=round(self.HEIGHT * scale))
                head.grid(row=0, column=0, sticky="ew", padx=10, pady=(4, 0))
                canvas.m_widget.grid(row=1, column=0, sticky="ew", padx=2)
                words.grid(row=2, column=0, sticky="ew", padx=10, pady=(2, 4))
                self.m_cards[title] = head, canvas, words
            self.m_sheet: FieldSheet = FieldSheet(
                self.m_frame, self.m_type, 210, columns=self.COLUMNS)
            self.m_sheet.m_frame.grid(row=1, column=0, columnspan=len(titles), sticky="ew",
                                      pady=(8, 0))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PricePanel: {exc}") from exc
        finally:
            pass

    def m_show(self, price: NeuronPrice, anew: bool = False) -> bool:
        """Show the numbers and what they do to the three networks."""
        try:
            self.__m_price, values = price, price.m_to_dict()
            fields: list[tuple[Any, ...]] = []
            for kind, title in self.KINDS.items():
                fields.append((f"#{kind}", title, "", (), ("", "")))
                fields += [(f"{kind}_{edge}", label, f"{values[f'{kind}_{edge}']:g}", (), ("", ""))
                           for edge, label in self.EDGES.items()]
            for name, label in self.PRICES:
                known = values.get(name, "")
                choices = tuple(self.NAMES.values()) if name == self.TRANSLATION else ()
                text = self.NAMES[known] if choices else "" if known == "" else f"{known:g}"
                fields.append((name, label, text, choices, ("", "")))
            self.m_sheet.m_show(fields, anew)
            return self.__m_examples()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_examples(self) -> bool:
        """Price the three networks; they are drawn only when their wiring has changed."""
        try:
            price = self.__m_price
            edges = tuple(price.m_edges(kind)[:2] for kind in price.KINDS)
            for title, genome in ExampleNetworks.s_All(price).items():
                head, canvas, words = self.m_cards[title]
                size = Population_Size(genome)
                cost = price.m_price(size["wiring"])
                head.configure(text=f"{title} \u00b7 price {cost:,.1f} \u00b7 "
                                    f"{size['neurons']} neurons, {size['links']:,} connections")
                words.configure(text="\n".join(
                    self.s_Line(price, cost, translation) for translation in self.NAMES))
                if edges != self.__m_drawn:
                    canvas.m_show(ExampleNetworks.s_View(genome))
            self.__m_drawn = edges
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Line(price: NeuronPrice, cost: float | None, translation: str) -> str:
        """Return what a price costs by a translation; the one in use has a mark."""
        try:
            stage, whole = (min(PricePanel.MOST, 100.0 * price.m_cut(cost, part, translation))
                            for part in (False, True))
            mark = "\u2713 " if translation == price.m_translation else ""
            return (f"{mark}{PricePanel.NAMES[translation]}: \u2212{stage:.1f} % in the stage, "
                    f"\u2212{whole:.1f} % in total")
        except Exception:
            raise
        finally:
            pass

    def m_type(self, name: str, value: str) -> str:
        """Take a typed number or a picked translation; returns why not, or an empty text."""
        try:
            known = self.__m_price.m_to_dict()
            if name == self.TRANSLATION:
                known[name] = next(key for key, shown in self.NAMES.items() if shown == value)
            else:
                known[name] = float(value.strip().replace(",", ".").rstrip("% "))
        except (ValueError, StopIteration) as exc:
            return AppLog.s_Expected(exc, f"'{value}' is not a number.")
        else:
            try:
                return self.__m_on_change(
                    NeuronPrice(**{f"m_{one}": number for one, number in known.items()}))
            except ValueError as exc:
                return AppLog.s_Expected(exc, str(exc))
        finally:
            pass
