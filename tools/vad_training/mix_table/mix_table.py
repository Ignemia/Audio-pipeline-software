"""The table of what every network trains with."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class MixTable:
    """A line per network: shares in percent, number of scenes, and the shares as a bar.

    A line counts once its shares are 100 % together, or all are empty: then it trains with the
    scenes as they were prepared.
    """

    KINDS: tuple[tuple[str, str], ...] = (
        ("Noise only", "#64748b"), ("Speech", "#38bdf8"), ("Whisper", "#a78bfa"),
        ("Singing", "#f0a030"),
    )
    BAR: tuple[int, int] = (110, 10)
    ALL: str = "all"  # scenes

    def __init__(
        self, parent: Any, settings: StudioSettings, on_message: Callable[[str], Any], scale: float
    ) -> None:
        """Build the table."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_settings: StudioSettings = settings
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_scale: float = scale
            self.__m_prepared: tuple[float, ...] = ()
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            heads = ("Network", *(name for name, _ in self.KINDS), "Scenes", "")
            for place, head in enumerate(heads):
                colour = T.MUTED if not 1 <= place <= 4 else self.KINDS[place - 1][1]
                ui.CTkLabel(self.m_frame, text=head, font=T.s_Font(11), text_color=colour).grid(
                    row=0, column=place, sticky="w" if not place else "", padx=(0, 8)
                )
            self.m_fields: dict[str, list[Any]] = {}
            self.m_notes: dict[str, Any] = {}
            self.__m_bars: dict[str, Any] = {}
            names = (*TrainingProgram.SOUNDS, StudioSettings.WHOLE)
            titles = (*TrainingProgram.TITLES[:4], "Joined, Smaller")
            for line, (name, title) in enumerate(zip(names, titles, strict=True)):
                row = 2 * line + 1
                ui.CTkLabel(self.m_frame, text=title, font=T.s_Font(13, True),
                            text_color=T.TEXT).grid(row=row, column=0, sticky="w", padx=(0, 14))
                self.m_fields[name] = []
                for place in range(5):
                    field = ui.CTkEntry(
                        self.m_frame, width=56, height=28, font=T.s_Font(12), justify="center",
                        fg_color=T.RAISED, border_color=T.BORDER,
                    )
                    for event in ("<Return>", "<FocusOut>"):
                        field.bind(event, lambda _, name=name: self.m_take(name))
                    field.grid(row=row, column=place + 1, padx=(0, 8), pady=(8, 0))
                    self.m_fields[name].append(field)
                bar = tk.Canvas(
                    self.m_frame, width=round(self.BAR[0] * scale), height=round(
                        self.BAR[1] * scale), bg=T.PANEL, highlightthickness=0,
                )
                bar.grid(row=row, column=6, padx=(4, 0), pady=(8, 0))
                note = ui.CTkLabel(self.m_frame, text="", font=T.s_Font(11), height=14,
                                   text_color=T.MUTED, anchor="w")
                note.grid(row=row + 1, column=1, columnspan=6, sticky="w")
                self.__m_bars[name], self.m_notes[name] = bar, note
                self.__m_fill(name)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize MixTable: {exc}") from exc
        finally:
            pass

    def __m_fill(self, name: str) -> bool:
        """Put the stored values into the fields of a line."""
        try:
            mix = self.__m_settings.m_mix(name)
            shares = mix.m_shares()
            texts = [f"{share:g}" if any(shares) else "" for share in shares]
            for field, text in zip(
                self.m_fields[name], (*texts, str(mix.m_scenes) if mix.m_scenes else self.ALL),
                strict=True,
            ):
                field.delete(0, "end")
                field.insert(0, text)
            return self.__m_describe(name)
        except Exception:
            raise
        finally:
            pass

    def __m_describe(self, name: str) -> bool:
        """Draw the bar and say what the line means."""
        try:
            mix = self.__m_settings.m_mix(name)
            own = any(mix.m_shares())
            shares = mix.m_shares() if own else self.__m_prepared
            bar, x = self.__m_bars[name], 0.0
            bar.delete("all")
            wide, high = (size * self.__m_scale for size in self.BAR)
            for share, (_, colour) in zip(shares, self.KINDS, strict=False):
                end = x + wide * share / 100.0
                bar.create_rectangle(x, 0, end, high, fill=colour, outline="")
                x = end
            self.m_notes[name].configure(
                text="own mix" if own else "as prepared", text_color=T.MUTED
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_prepared(self, shares: tuple[float, ...]) -> bool:
        """Tell the table what was prepared, in percent by VoiceKind."""
        try:
            if shares == self.__m_prepared:
                return False
            self.__m_prepared = shares
            return all(map(self.__m_describe, self.m_fields))
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Read(texts: list[str]) -> SceneMix:
        """Return the mix of a line; raises ValueError saying what is missing."""
        try:
            numbers = []
            for text in texts:
                plain = text.strip().replace(",", ".").rstrip("% ")
                plain = "" if plain == MixTable.ALL else plain
                try:
                    numbers.append(float(plain or 0.0))
                except ValueError as exc:
                    raise ValueError(f"'{text}' is not a number") from exc
            return SceneMix(*numbers[:4], m_scenes=int(numbers[4]))
        except ValueError:
            raise
        finally:
            pass

    def m_take(self, name: str) -> bool:
        """Use a line when it is complete, else say what is missing; what is typed stays."""
        try:
            mix = self.s_Read([field.get() for field in self.m_fields[name]])
            if mix == self.__m_settings.m_mix(name):
                return self.__m_describe(name)
            self.__m_settings.m_set_mix(name, mix)
            self.__m_on_message("The next round of this network trains with it.")
            return self.__m_describe(name)
        except (ValueError, OSError) as exc:
            self.m_notes[name].configure(text=f"Not used yet. {exc}", text_color=T.WARNING)
            return False
        finally:
            pass
