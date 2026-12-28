"""Where the user sets what large networks cost."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.size_rule import SizeRule
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost


class SizePanel:
    """Two columns: networks for one voice, and the combined ones. Below, what sizes cost."""

    GROUPS: tuple[tuple[str, str], ...] = (
        (StudioSettings.SINGLE, "Networks for one voice, and Noise"),
        (StudioSettings.WHOLE, "Joined and Smaller"),
    )
    LABELS: dict[str, str] = {
        "neurons_free": "Neurons that cost nothing, up to", "neurons_most": "Limit of neurons",
        "neurons_cost": "Punishment at that limit, % of the points",
        "neurons_beyond": "Punishment per 10 % more neurons, % of the points",
        "links_free": "Connections that cost nothing, up to",
        "links_most": "Limit of connections",
        "links_cost": "Punishment at that limit, % of the points",
        "links_beyond": "Punishment per 10 % more connections, % of the points",
    }
    STEPS: tuple[float, ...] = (0.25, 0.5, 0.75, 1.0, 1.1)  # of the limit, for the examples

    def __init__(
        self, parent: Any, on_change: Callable[[str, SizeRule], str],
        best: Callable[[], dict[str, tuple[float, float]]],
    ) -> None:
        """Build both columns; best returns neurons and connections of the networks by title."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[str, SizeRule], str] = on_change
            self.__m_best: Callable[[], dict[str, tuple[float, float]]] = best
            self.__m_rules: dict[str, SizeRule] = {}
            self.m_sheets: dict[str, FieldSheet] = {}
            self.m_words: dict[str, Any] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            for place, (group, title) in enumerate(self.GROUPS):
                self.m_frame.grid_columnconfigure(place, weight=1, uniform="half")
                column = ui.CTkFrame(self.m_frame, fg_color="transparent")
                column.grid(row=0, column=place, sticky="new", padx=(40 * place, 0))
                column.grid_columnconfigure(0, weight=1)
                ui.CTkLabel(column, text=title, font=T.s_Font(15, True), text_color=T.TEXT,
                            anchor="w").grid(row=0, column=0, sticky="ew", pady=(4, 6))
                sheet = FieldSheet(
                    column, lambda name, value, group=group: self.m_type(group, name, value), 330)
                sheet.m_frame.grid(row=1, column=0, sticky="ew")
                words = ui.CTkLabel(column, text="", font=T.s_Font(12), text_color=T.MUTED,
                                    anchor="w", justify="left", wraplength=500)
                words.grid(row=2, column=0, sticky="ew", pady=(10, 0))
                self.m_sheets[group], self.m_words[group] = sheet, words
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SizePanel: {exc}") from exc
        finally:
            pass

    def m_show(self, rules: dict[str, SizeRule], anew: bool = False) -> bool:
        """Show the numbers and what they mean."""
        try:
            self.__m_rules = dict(rules)
            for group, sheet in self.m_sheets.items():
                values = rules[group].m_to_dict()
                sheet.m_show([(name, label, f"{values[name]:g}", (), ("", ""))
                              for name, label in self.LABELS.items()], anew)
                self.m_words[group].configure(text=self.__m_examples(group))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_examples(self, group: str) -> str:
        """Return what some sizes cost, and the networks there are now."""
        try:
            rule = self.__m_rules[group]
            neurons = [round(step * rule.m_neurons_most) for step in self.STEPS]
            links = [round(step * rule.m_links_most) for step in self.STEPS]
            lines = [
                "Neurons cost: " + ", ".join(
                    f"{count:,}: {rule.m_cost(count, None):.1f} %" for count in neurons),
                "Connections cost: " + ", ".join(
                    f"{count:,}: {rule.m_cost(None, count):.1f} %" for count in links)]
            if group == StudioSettings.SINGLE:
                lines += [f"{title} now: {size[0]:g} neurons cost "
                          f"{rule.m_cost(size[0], None):.1f} %, {size[1]:,.0f} connections "
                          f"{rule.m_cost(None, size[1]):.1f} %"
                          for title, size in self.__m_best().items()]
            return "\n".join(lines)
        except Exception:
            raise
        finally:
            pass

    def m_type(self, group: str, name: str, value: str) -> str:
        """Take a typed number; returns why not, or an empty text."""
        try:
            known = self.__m_rules[group]
            number = float(value.strip().replace(",", ".").rstrip("% "))
        except ValueError as exc:
            return AppLog.s_Expected(exc, f"'{value}' is not a number.")
        else:
            try:
                changed = SizeRule(**{f"m_{one}": number if one == name else old
                                      for one, old in known.m_to_dict().items()})
            except ValueError as exc:
                return AppLog.s_Expected(exc, str(exc))
            return self.__m_on_change(group, changed)
        finally:
            pass
