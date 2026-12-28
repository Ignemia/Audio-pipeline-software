"""The table of what every network trains with."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class MixTable:
    """A line per network: a slider for the share of each kind of scene, and how many scenes.

    A line that nobody changed trains with the scenes as they were prepared, and shows their
    shares. Its button brings it back to that.
    """

    KINDS: tuple[tuple[str, str], ...] = (
        ("Noise only", "#64748b"), ("Speech", "#38bdf8"), ("Whisper", "#a78bfa"),
        ("Singing", "#f0a030"),
    )
    WHOLE: float = 100.0
    WIDE: int = 225  # of a slider
    ALL: str = "all"  # scenes
    PREPARED: str = "As prepared"
    NEXT: str = "The next round of this network trains with it."

    def __init__(
        self, parent: Any, settings: StudioSettings, on_message: Callable[[str], Any]
    ) -> None:
        """Build the table."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_settings: StudioSettings = settings
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_prepared: tuple[float, ...] = (self.WHOLE / len(self.KINDS),) * 4
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            heads = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            heads.grid(row=0, column=1, sticky="w")
            for place, (head, colour) in enumerate(self.KINDS):
                self.__m_ui.CTkLabel(
                    heads, text=head, font=T.s_Font(11), text_color=colour, width=self.WIDE,
                    anchor="w",
                ).grid(row=0, column=place, padx=(0, SplitSliders.GAP))
            self.__m_ui.CTkLabel(self.m_frame, text="Scenes", font=T.s_Font(11),
                                 text_color=T.MUTED).grid(row=0, column=2)
            self.m_shares: dict[str, SplitSliders] = {}
            self.m_scenes: dict[str, Any] = {}
            self.m_notes: dict[str, Any] = {}
            self.m_resets: dict[str, Any] = {}
            names = (*TrainingProgram.SOUNDS, StudioSettings.WHOLE)
            titles = (*TrainingProgram.TITLES[:4], "Joined,\nSmaller")
            for line, (name, title) in enumerate(zip(names, titles, strict=True)):
                self.__m_build(name, title, 2 * line + 1)
                self.__m_fill(name)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize MixTable: {exc}") from exc
        finally:
            pass

    def __m_build(self, name: str, title: str, row: int) -> bool:
        """Make the line of a network."""
        try:
            ui = self.__m_ui
            ui.CTkLabel(
                self.m_frame, text=title, font=T.s_Font(13, True), text_color=T.TEXT, anchor="w",
                justify="left",
            ).grid(row=row, column=0, sticky="nw", padx=(0, 14), pady=(8, 0))
            shares = SplitSliders(
                self.m_frame, tuple((kind, head, colour, 0.0, self.WHOLE) for kind, (head, colour)
                                    in zip(SceneMix.NAMES, self.KINDS, strict=True)),
                self.WHOLE, 1.0, lambda values: self.m_take(name, values), " %", self.WIDE,
            )
            shares.m_frame.grid(row=row, column=1, sticky="w", pady=(8, 0))
            field = ui.CTkEntry(
                self.m_frame, width=56, height=28, font=T.s_Font(12), justify="center",
                fg_color=T.RAISED, border_color=T.BORDER,
            )
            for event in ("<Return>", "<FocusOut>"):
                field.bind(event, lambda _: self.m_count(name))
            field.grid(row=row, column=2, sticky="n", pady=(8, 0))
            foot = ui.CTkFrame(self.m_frame, fg_color="transparent")
            foot.grid(row=row + 1, column=1, columnspan=2, sticky="w")
            note = ui.CTkLabel(foot, text="", font=T.s_Font(11), height=20, text_color=T.MUTED)
            note.grid(row=0, column=0, sticky="w", padx=(0, 8))
            reset = ui.CTkButton(
                foot, text=self.PREPARED, command=lambda: self.m_reset(name), width=80, height=20,
                font=T.s_Font(10), fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT,
            )
            reset.grid(row=0, column=1)
            self.m_shares[name], self.m_scenes[name] = shares, field
            self.m_notes[name], self.m_resets[name] = note, reset
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_fill(self, name: str) -> bool:
        """Show the stored values of a line."""
        try:
            mix = self.__m_settings.m_mix(name)
            field = self.m_scenes[name]
            field.delete(0, "end")
            field.insert(0, str(mix.m_scenes) if mix.m_scenes else self.ALL)
            return self.__m_describe(name)
        except Exception:
            raise
        finally:
            pass

    def m_show(self) -> bool:
        """Show the stored values of every network."""
        try:
            return all(map(self.__m_fill, self.m_shares))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_describe(self, name: str) -> bool:
        """Show the shares and say where they come from."""
        try:
            mix = self.__m_settings.m_mix(name)
            own = any(mix.m_shares())
            shares = mix.m_shares() if own else self.__m_prepared
            self.m_shares[name].m_show(dict(zip(SceneMix.NAMES, shares, strict=True)))
            self.m_notes[name].configure(
                text="own mix" if own else self.PREPARED.lower(), text_color=T.MUTED)
            if own:
                self.m_resets[name].grid()
            else:
                self.m_resets[name].grid_remove()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_store(self, name: str, mix: SceneMix) -> bool:
        """Keep a mix and say from when it counts."""
        try:
            self.__m_settings.m_set_mix(name, mix)
            self.__m_on_message(self.NEXT)
            return self.__m_describe(name)
        except Exception:
            raise
        finally:
            pass

    def m_prepared(self, shares: tuple[float, ...]) -> bool:
        """Tell the table what was prepared, in percent by VoiceKind."""
        try:
            if shares == self.__m_prepared or not any(shares):
                return False
            self.__m_prepared = shares
            return all(map(self.__m_describe, self.m_shares))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Scenes(text: str) -> int:
        """Return a typed number of scenes, 0 for all; raises ValueError when it is none."""
        try:
            plain = text.strip().lower()
            return 0 if plain in ("", MixTable.ALL) else int(plain)
        except ValueError as exc:
            raise ValueError(f"'{text}' is not a number") from exc
        finally:
            pass

    def m_take(self, name: str, shares: dict[str, float]) -> str:
        """Use the shares of the sliders; returns why they cannot be used, or an empty text."""
        try:
            mix = self.__m_settings.m_mix(name)
            self.__m_store(name, SceneMix(
                *(shares[kind] for kind in SceneMix.NAMES), m_scenes=mix.m_scenes))
            return ""
        except (KeyError, ValueError, OSError) as exc:
            return AppLog.s_Expected(exc, str(exc))
        finally:
            pass

    def m_count(self, name: str) -> bool:
        """Use the typed number of scenes, else say what is wrong; what is typed stays."""
        try:
            mix = self.__m_settings.m_mix(name)
            count = self.s_Scenes(self.m_scenes[name].get())
            if count == mix.m_scenes:
                return self.__m_describe(name)
            return self.__m_store(name, SceneMix(*mix.m_shares(), m_scenes=count))
        except (ValueError, OSError) as exc:
            AppLog.s_Expected(exc, None)
            self.m_notes[name].configure(text=f"Not used yet. {exc}", text_color=T.WARNING)
            return False
        finally:
            pass

    def m_reset(self, name: str) -> bool:
        """Train with the scenes as they were prepared again."""
        try:
            scenes = self.__m_settings.m_mix(name).m_scenes
            return self.__m_store(name, SceneMix(m_scenes=scenes))
        except (ValueError, OSError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
