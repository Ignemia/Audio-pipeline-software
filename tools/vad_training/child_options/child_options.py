"""How a hand-made network enters the next generation."""

from typing import Any

from tools.vad_training.child_mutation import ChildMutation
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ChildOptions:
    """The defaults make it exactly one ordinary child. The first copy is always exact."""

    EACH: str = "into each batch"
    TOTAL: str = "into the whole generation"
    LOWEST: str = "Child of the weakest parents"
    RANDOM: str = "Random child"
    PRETRAINED_COPIES: int = 6  # per batch: the network itself and five mutations
    EVERY: str = "Every NEAT runner"
    KINDS: tuple[tuple[str, str], ...] = (
        ("change", "Change weights"), ("flip", "Flip weights"),
        ("links_on", "Links on"), ("links_off", "Links off"),
        ("add_neuron", "Add neuron"), ("remove_neuron", "Remove neuron"),
    )

    def __init__(self, parent: Any) -> None:
        """Build the option fields."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            look = {"height": 28, "font": T.s_Font(12), "fg_color": T.RAISED}
            field = {**look, "width": 60, "justify": "right", "border_color": T.BORDER}
            self.__m_copies: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_keep: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_copies.insert(0, "1")
            self.__m_keep.insert(0, "0")
            self.__m_place: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.EACH, self.TOTAL], button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), **look,
            )
            self.__m_step: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_share: Any = ui.CTkEntry(self.m_frame, **field)
            self.__m_step.insert(0, "20")
            self.__m_share.insert(0, "10")
            kinds = ui.CTkFrame(self.m_frame, fg_color="transparent")
            kinds.grid_columnconfigure((0, 1), weight=1, uniform="k")
            self.__m_kinds: dict[str, Any] = {}
            for index, (name, title) in enumerate(self.KINDS):
                switch = ui.CTkSwitch(
                    kinds, text=title, font=T.s_Font(11), text_color=T.MUTED, width=120,
                    progress_color=T.ACCENT, switch_height=14, switch_width=28,
                )
                switch.grid(row=index // 2, column=index % 2, sticky="w", pady=1)
                self.__m_kinds[name] = switch
            self.__m_kinds["change"].select()
            self.__m_target: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.EVERY], button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), **look,
            )
            self.__m_runners: list[str] = []
            self.__m_replace: Any = ui.CTkOptionMenu(
                self.m_frame, values=[self.LOWEST, self.RANDOM], button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(12), **look,
            )
            def Title(text: str, row: int, wide: bool = False) -> bool:
                """Put a caption in front of or above a field."""
                ui.CTkLabel(
                    self.m_frame, text=text, font=T.s_Font(12), text_color=T.MUTED, anchor="w"
                ).grid(row=row, column=0, columnspan=2 if wide else 1, sticky="w", pady=2)
                return True

            Title("Into which runner", 0, True)
            self.__m_target.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))
            Title("At the start of the next generation, place", 2, True)
            pair = ui.CTkFrame(self.m_frame, fg_color="transparent")
            pair.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 4))
            pair.grid_columnconfigure(1, weight=1)
            self.__m_copies.grid(in_=pair, row=0, column=0, padx=(0, 6))
            self.__m_place.grid(in_=pair, row=0, column=1, sticky="ew")
            self.__m_copies.lift()
            self.__m_place.lift()
            Title("Mutate every copy but the first", 4, True)
            kinds.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 2))
            Title("Weights change by about, %", 6)
            self.__m_step.grid(row=6, column=1, sticky="e", pady=2)
            Title("Share of weights and links hit, %", 7)
            self.__m_share.grid(row=7, column=1, sticky="e", pady=2)
            Title("Protect for generations", 8)
            self.__m_keep.grid(row=8, column=1, sticky="e", pady=2)
            Title("Each copy takes the place of a", 9, True)
            self.__m_replace.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ChildOptions: {exc}") from exc
        finally:
            pass

    def m_set_runners(self, names: list[str]) -> bool:
        """Offer these runners; a choice that is still possible stays."""
        try:
            if names != self.__m_runners:
                self.__m_runners = list(names)
                self.__m_target.configure(values=[self.EVERY, *names])
                if self.__m_target.get() not in names:
                    self.__m_target.set(self.EVERY)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_runners(self) -> list[str]:
        """Return the names of the chosen runners."""
        try:
            chosen = self.__m_target.get()
            return list(self.__m_runners) if chosen == self.EVERY else [chosen]
        except Exception:
            return []
        finally:
            pass

    def __m_percent(self, field: Any, title: str, most: float) -> float:
        """Return a field in percent as a share; raises ValueError with a readable reason."""
        try:
            text = field.get().strip().replace(",", ".")
            value = float(text) if text.replace(".", "", 1).isdigit() else -1.0
            if not 0.0 < value <= most:
                raise ValueError(f"{title} must be above 0 and at most {most:g} %")
            return value / 100.0
        except ValueError:
            raise
        finally:
            pass

    def m_mutation(self) -> ChildMutation | None:
        """Return the chosen changes; None when every kind is switched off."""
        try:
            chosen = {name: bool(switch.get()) for name, switch in self.__m_kinds.items()}
            if not any(chosen.values()):
                return None
            step = self.__m_percent(self.__m_step, "The change of weights", 200.0)
            return ChildMutation(
                step, self.__m_percent(self.__m_share, "The share hit", 100.0), **chosen
            )
        except ValueError:
            raise
        finally:
            pass

    def m_request(
        self, genome: Any, parent_id: int, population: int, batches: int = 1,
        pretrained: bool = False,
    ) -> ManualChildRequest:
        """Return the request for the trainer; raises ValueError with a readable reason."""
        try:
            copies, keep = self.__m_copies.get().strip(), self.__m_keep.get().strip()
            each = self.__m_place.get() == self.EACH
            most = max(1, population // 10 // (batches if each else 1))
            most = max(most, self.PRETRAINED_COPIES) if pretrained else most
            if not copies.isdigit() or not 1 <= int(copies) <= most:
                raise ValueError(f"Copies must be a number from 1 to {most}")
            if not keep.isdigit() or int(keep) > 1000:
                raise ValueError("Protection must be a number from 0 to 1000")
            lowest = self.__m_replace.get() == self.LOWEST
            return ManualChildRequest(
                genome, parent_id, int(copies), False, int(keep),
                ManualChildRequest.REPLACE_LOWEST if lowest
                else ManualChildRequest.REPLACE_RANDOM,
                per_batch=each, mutation=self.m_mutation(),
            )
        except ValueError:
            raise
        finally:
            pass
