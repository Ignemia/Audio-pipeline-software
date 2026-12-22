"""Every training number of one method, to see and to change."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.window_memory import WindowMemory


class SettingsPanel:
    """Shows the settings of exactly the picked run, such as NEAT 1; others are not touched.

    NEAT takes changes while it runs, between two generations. GRU and HYBRID read them at start.
    Number 5 of a method is the control with the standard values and cannot be changed.
    """

    def __init__(
        self, parent: Any, root: Path, on_message: Callable[[str], Any], memory: WindowMemory
    ) -> None:
        """Bind the runs folder; the fields are built for the first run shown."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_root: Path = root
            self.__m_memory: WindowMemory = memory
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_fields: dict[str, Any] = {}
            self.__m_shown: str = ""
            self.__m_draft: str = ""
            self.__m_row: dict[str, Any] | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.__m_title: Any = self.__m_ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=280,
            )
            self.__m_title.grid(row=0, column=0, sticky="ew", padx=6, pady=(0, 6))
            self.__m_area: Any = self.__m_ui.CTkScrollableFrame(
                self.m_frame, fg_color="transparent", width=270
            )
            self.__m_area.grid(row=1, column=0, sticky="nsew")
            self.__m_area.grid_columnconfigure(0, weight=1)
            look = {"height": 32, "corner_radius": 8, "font": T.s_Font(12)}
            self.__m_now: Any = self.__m_ui.CTkButton(
                self.m_frame, text="Apply to this run", command=self.__m_press_now,
                fg_color=T.ACCENT, hover_color=T.ACCENT_LIGHT, **look,
            )
            self.__m_new: Any = self.__m_ui.CTkButton(
                self.m_frame, text="Save for new runs", command=self.__m_press_new,
                fg_color=T.RAISED, hover_color=T.BORDER, **look,
            )
            self.__m_now.grid(row=2, column=0, sticky="ew", padx=6, pady=(8, 6))
            self.__m_new.grid(row=3, column=0, sticky="ew", padx=6)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SettingsPanel: {exc}") from exc
        finally:
            pass

    def __m_build(self, kind: str) -> bool:
        """Create one line per setting."""
        try:
            for index, (name, title, *_) in enumerate(TrainingSettings.SPECS[kind]):
                self.__m_ui.CTkLabel(
                    self.__m_area, text=title, font=T.s_Font(12), text_color=T.TEXT, anchor="w",
                    justify="left", wraplength=158,
                ).grid(row=index, column=0, sticky="w", pady=3)
                field = self.__m_ui.CTkEntry(
                    self.__m_area, width=92, height=28, font=T.s_Font(12), justify="right",
                    fg_color=T.RAISED, border_color=T.BORDER, text_color=T.TEXT,
                )
                field.grid(row=index, column=1, sticky="e", padx=(6, 4), pady=3)
                field.bind("<KeyRelease>", lambda _: self.__m_typed())
                self.__m_fields[name] = field
            return True
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, row: dict[str, Any]) -> bool:
        """Show a run's values; what is being typed is not overwritten."""
        try:
            kind = row["spec"].get("kind")
            self.__m_row = row
            control = TrainingSettings.s_IsControl(row["name"])
            live = row["state"] in ("running", "paused", "stopped", "interrupted")
            usable = kind == "neat" and live and not control
            self.__m_now.configure(
                state="normal" if usable else "disabled", fg_color=T.ACCENT if usable else T.RAISED
            )
            self.__m_new.configure(
                state="normal" if kind and not control else "disabled",
                text=f"Save for new {row['name']} runs",
            )
            if kind is None:
                self.__m_title.configure(text="This run is from an earlier round.")
                return False
            if not self.__m_fields:
                self.__m_build(kind)
            folder, name = Path(row["folder"]), row["name"]
            plan = TrainingSettings.s_Load(self.__m_root, kind, name).m_to_dict()
            own = (folder / TrainingSettings.FILE).is_file() and row["state"] != "waiting"
            differs = own and TrainingSettings.s_Load(folder, kind).m_to_dict() != plan
            if control:
                text = f"{name} is the control run: always the standard settings, not changeable."
            else:
                text = f"Settings of {name} only."
            if differs and live:
                text += " The run under way was started with other values."
            mark = f"{name}|{text}|{json.dumps(plan)}"
            if mark == self.__m_shown:
                return True
            self.__m_shown, self.__m_draft = mark, f"settings|{name}"
            self.__m_title.configure(text=text, text_color=T.MUTED)
            draft = {} if control else self.__m_memory.m_get(self.__m_draft) or {}
            for key, value in plan.items():
                shown = draft.get(key, np.format_float_positional(value, trim="-"))
                field = self.__m_fields[key]
                field.configure(state="normal", text_color=T.MUTED if control else T.TEXT)
                field.delete(0, "end")
                field.insert(0, shown)
                field.configure(state="disabled" if control else "normal")
            if draft:
                self.__m_title.configure(text=text + " You have unsaved changes.")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_refuse(self, reason: str) -> bool:
        """Say next to the fields why nothing was saved; it stays until something is typed."""
        try:
            self.__m_title.configure(text=f"Not saved. {reason}", text_color=T.WARNING)
            self.__m_on_message(f"Not saved. {reason}")
            return False
        except Exception:
            return False
        finally:
            pass

    def __m_typed(self) -> bool:
        """Remember what is being typed until it is saved or applied."""
        try:
            self.__m_title.configure(text="You have unsaved changes.", text_color=T.MUTED)
            return self.__m_memory.m_set(
                self.__m_draft, {n: f.get() for n, f in self.__m_fields.items()}
            )
        except Exception:
            return False
        finally:
            pass

    def __m_done(self) -> bool:
        """The typed values are stored: forget the draft and show the stored ones."""
        try:
            self.__m_memory.m_set(self.__m_draft, None)
            self.__m_shown = ""
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_read(self) -> TrainingSettings:
        """Return the values in the fields; raises ValueError with the reason."""
        try:
            if self.__m_row is None:
                raise ValueError("No run is shown")
            settings = TrainingSettings(self.__m_row["spec"].get("kind", "neat"))
            settings.m_change({name: f.get().strip() for name, f in self.__m_fields.items()})
            return settings
        except ValueError:
            raise
        finally:
            pass

    def __m_press_new(self) -> bool:
        """Use the values for this run's name from now on, in every later round too."""
        try:
            settings, name = self.__m_read(), self.__m_row["name"] if self.__m_row else ""
            if not name or not settings.m_save(self.__m_root, name):
                return self.__m_refuse("The settings file cannot be written.")
            self.__m_done()
            self.__m_on_message(f"Saved: new {name} runs use these values, no other run does.")
            return True
        except ValueError as exc:
            return self.__m_refuse(str(exc))
        finally:
            pass

    def __m_press_now(self) -> bool:
        """Change the shown NEAT run: live between two generations, or before it continues."""
        try:
            settings, row = self.__m_read(), self.__m_row
            if row is None:
                return False
            link = EvolutionRunFolder(Path(row["folder"]))
            if row["state"] in ("running", "paused"):
                link.m_send_command(link.SETTINGS, settings.m_to_dict())
                settings.m_save(link.m_path)
                when = "after the current generation"
            else:
                settings.m_save(link.m_path)
                when = "when it continues"
            settings.m_save(self.__m_root, row["name"])
            self.__m_done()
            self.__m_on_message(f"{row['name']} uses these values {when}, and in later rounds.")
            return True
        except ValueError as exc:
            return self.__m_refuse(str(exc))
        finally:
            pass
