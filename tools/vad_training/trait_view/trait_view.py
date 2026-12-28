"""The traits of a round, and the library of traits with a name."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.trait import Trait
from tools.vad_training.trait_library import TraitLibrary
from tools.vad_training.trait_store import TraitStore
from tools.vad_training.trait_words import TraitWords


class TraitView:
    """Left the traits, clearest first; right what the picked one is, and its name."""

    ROUND: str = "This runner"
    LIBRARY: str = "Library"
    COLUMNS: tuple[tuple[str, int], ...] = (
        ("Trait", 148), ("For", 82), ("", 22), ("Points", 52), ("Have it", 52))
    LINES: int = 4
    WIDE: int = 186
    NOTHING: str = ("No traits yet. NEAT looks for them in every generation; a network keeps "
                    "them from round to round.")
    PICK: str = "Pick a trait to see what it does and to give it a name."
    KEPT: str = "In the library"
    UNNAMED: str = "Type a name: it is saved at once"
    WAIT_MS: int = 500  # after the last key

    def __init__(
        self, parent: Any, library: TraitLibrary, on_pick: Callable[[Trait | None], Any],
        on_change: Callable[[], Any],
    ) -> None:
        """Build it; the owner places m_frame. on_change is called when names have changed."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_library: TraitLibrary = library
            self.__m_on_pick: Callable[[Trait | None], Any] = on_pick
            self.__m_on_change: Callable[[], Any] = on_change
            self.__m_lines: dict[str, dict[str, Any]] = {}
            self.__m_origin: tuple[str, str] = ("", "")
            self.__m_column: str = ""  # the runner whose traits are shown
            self.__m_picked: str = ""
            self.__m_later: str = ""
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_side: Any = ui.CTkSegmentedButton(
                self.m_frame, values=[self.ROUND, self.LIBRARY], command=self.m_turn,
                font=T.s_Font(11), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED)
            self.m_side.set(self.ROUND)
            self.m_side.grid(row=0, column=0, sticky="w", padx=(6, 0), pady=(0, 4))
            self.m_close: Any = ui.CTkButton(
                self.m_frame, text="Close", command=lambda: self.m_pick(""), width=60,
                height=24, font=T.s_Font(11), fg_color=T.RAISED, hover_color=T.BORDER,
                text_color=T.TEXT)
            self.m_close.grid(row=0, column=0, sticky="e", pady=(0, 4))
            self.m_list: PickList = PickList(self.m_frame, self.COLUMNS, self.m_pick, True)
            self.m_list.m_table.configure(height=self.LINES)
            self.m_list.m_frame.grid(row=1, column=0, sticky="nsew")
            right = ui.CTkFrame(self.m_frame, fg_color="transparent")
            right.grid(row=0, column=1, rowspan=2, sticky="new", padx=(10, 6))
            self.m_words: Any = ui.CTkLabel(
                right, text=self.PICK, font=T.s_Font(11), text_color=T.MUTED, anchor="nw",
                justify="left", wraplength=self.WIDE, width=self.WIDE, height=92)
            self.m_words.grid(row=0, column=0, columnspan=2, sticky="new")
            self.m_name: Any = ui.CTkEntry(
                right, width=self.WIDE, height=26, font=T.s_Font(12), fg_color=T.RAISED,
                border_color=T.BORDER)
            self.m_name.bind("<KeyRelease>", lambda _: self.m_typed())
            for event in ("<Return>", "<FocusOut>"):
                self.m_name.bind(event, lambda _: self.m_save())
            self.m_name.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 4))
            self.m_state: Any = ui.CTkLabel(
                right, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w")
            self.m_state.grid(row=2, column=0, sticky="w")
            self.m_drop: Any = ui.CTkButton(
                right, text="Remove", command=self.m_remove, width=66, height=24,
                font=T.s_Font(11), fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT)
            self.m_drop.grid(row=2, column=1, sticky="e")
            self.__m_tell()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize TraitView: {exc}") from exc
        finally:
            pass

    def m_turn(self, side: str) -> bool:
        """Show the round or the library."""
        try:
            self.m_side.set(side)
            self.__m_drop_pick()
            return self.m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_drop_pick(self) -> bool:
        """Nothing is picked any more: the name field and the marks in the drawing go."""
        try:
            if not self.__m_picked:
                return False
            self.__m_picked = ""
            self.m_name.delete(0, "end")
            self.__m_on_pick(None)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_show(self, column: str, sound: str, place: str) -> bool:
        """Show a runner's traits; sound and place say in the library where one is from."""
        try:
            if column != self.__m_column:
                self.m_save()  # what was typed for one of the runner before
                if self.m_side.get() == self.ROUND:
                    self.__m_drop_pick()
            self.__m_column, self.__m_origin = column, (sound, place)
            return self.m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_draw(self) -> bool:
        """Read the traits and show them."""
        try:
            named = {entry["id"]: entry for entry in self.m_library.m_all()}
            if self.m_side.get() == self.LIBRARY:
                self.__m_lines = named
            else:
                self.__m_lines = {}
                for trait, times in TraitStore.s_All(
                        TraitStore.s_File(self.m_library.m_root, self.__m_column)):
                    own = TraitLibrary.s_Id(trait, times)
                    self.__m_lines[own] = {
                        "name": named.get(own, {}).get("name", ""), "times": times,
                        "trait": trait, "sound": self.__m_origin[0], "round": self.__m_origin[1]}
            if self.__m_picked not in self.__m_lines:
                self.__m_drop_pick()
            most = ShownSchemes.c_Stage.m_most()
            self.m_list.m_show([(own, (
                line["name"] or TraitWords.s_Short(line["trait"], line["times"]),
                TraitWords.s_Job(line["trait"]), line["trait"].m_label(),
                f"{line['trait'].m_effect * most:+,.0f}", f"{line['trait'].m_share:.0%}"),
                "good" if line["trait"].m_effect > 0.0 else "bad")
                for own, line in self.__m_lines.items()], self.__m_picked)
            return self.__m_tell()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_tell(self, problem: str = "") -> bool:
        """Say what the picked trait is, and whether it has a name."""
        try:
            line = self.__m_lines.get(self.__m_picked)
            text = problem or (self.PICK if self.__m_lines else self.NOTHING)
            if line is not None and not problem:
                where = " \u00b7 ".join(part for part in (line["sound"], line["round"]) if part)
                text = TraitWords.s_Long(
                    line["trait"], line["times"], ShownSchemes.c_Stage.m_most())
                text = f"{text}\n{where}" if self.m_side.get() == self.LIBRARY else text
            self.m_words.configure(text=text, text_color=T.WARNING if problem else T.MUTED)
            for widget, there in (
                (self.m_name, line is not None), (self.m_state, line is not None),
                (self.m_drop, bool(line and line["name"])), (self.m_close, line is not None)):
                (widget.grid if there else widget.grid_remove)()
            self.m_state.configure(text=self.KEPT if line and line["name"] else self.UNNAMED)
            return line is not None
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, own: str) -> bool:
        """A trait was clicked; "": it is closed."""
        try:
            self.m_save()  # what was typed for another one
            if not own:
                self.__m_drop_pick()
                self.m_draw()
                return True
            line = self.__m_lines[own]
            self.__m_picked = own
            self.m_name.delete(0, "end")
            self.m_name.insert(0, line["name"])
            self.__m_tell()
            self.__m_on_pick(line["trait"])
            return True
        except KeyError:
            return False
        finally:
            pass

    def m_typed(self) -> bool:
        """A key was pressed in the name: it is saved after the last one."""
        try:
            if self.__m_later:
                self.m_frame.after_cancel(self.__m_later)
            self.__m_later = self.m_frame.after(self.WAIT_MS, self.m_save)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_save(self) -> bool:
        """Keep the picked trait under the typed name; False when there is nothing to save."""
        try:
            if self.__m_later:
                self.m_frame.after_cancel(self.__m_later)
                self.__m_later = ""
            line = self.__m_lines.get(self.__m_picked)
            if line is None or self.m_name.get().strip() in ("", line["name"]):
                return False
            self.m_library.m_save(self.m_name.get(), line["trait"], line["times"], line["sound"],
                                  line["round"])
            self.m_draw()
            self.__m_on_change()
            return True
        except (ValueError, OSError) as exc:
            AppLog.s_Expected(exc, None)
            self.__m_tell(str(exc))
            return False
        finally:
            pass

    def m_remove(self) -> bool:
        """Take the picked trait out of the library; in its round it stays without a name."""
        try:
            self.m_name.delete(0, "end")
            gone = self.m_library.m_remove(self.__m_picked)
            self.m_draw()
            self.__m_on_change()
            return gone
        except OSError as exc:
            AppLog.s_Expected(exc, None)
            self.__m_tell(str(exc))
            return False
        finally:
            pass
