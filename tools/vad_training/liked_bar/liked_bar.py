"""The buttons "Modify network" and "I like this one" next to a drawn network."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.liked_network_store import LikedNetworkStore
from tools.vad_training.liked_teacher_store import LikedTeacherStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.torch_module_host import TorchModuleHost


class LikedBar:
    """One click prefers the drawn network, a second click takes it back.

    A NEAT or HYBRID network is kept and bred by its runner, and the next round is built from it. A
    GRU cannot be bred: a liked one teaches HYBRID, and the next GRU runs start from it.
    """

    LIKE: str = "I like this one"
    LIKED: str = "\u2665 Liked"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, on_edit: Callable[[], Any],
        on_message: Callable[[str], Any],
    ) -> None:
        """Build the buttons; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_likes: LikedNetworkStore = LikedNetworkStore(store.m_root)
            self.__m_teachers: LikedTeacherStore = LikedTeacherStore(store)
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_row: dict[str, Any] | None = None
            self.__m_liked: LikedNetwork | None = None
            self.__m_mark: str = ""
            self.__m_known: Any = None
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure((0, 1), weight=1, uniform="b")
            look = {"height": 32, "width": 128, "corner_radius": 8, "font": T.s_Font(12),
                    "fg_color": "transparent", "border_width": 1, "hover_color": T.RAISED}
            self.m_edit: Any = ui.CTkButton(
                self.m_frame, text="Modify network", command=on_edit, border_color=T.ACCENT, **look
            )
            self.__m_like: Any = ui.CTkButton(
                self.m_frame, text=self.LIKE, command=self.m_press, border_color=T.SUCCESS, **look
            )
            self.__m_all: Any = ui.CTkButton(
                self.m_frame, text="", command=self.m_forget_all, height=22, corner_radius=8,
                font=T.s_Font(11), fg_color="transparent", hover_color=T.RAISED,
                text_color=T.MUTED,
            )
            self.m_edit.grid(row=0, column=0, sticky="ew", padx=(0, 5))
            self.__m_like.grid(row=0, column=1, sticky="ew", padx=(5, 0))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize LikedBar: {exc}") from exc
        finally:
            pass

    def m_show(self, row: dict[str, Any] | None, generation: int = -1) -> bool:
        """Bind to a run's front runner (-1) or to the winner of a generation."""
        try:
            known = None if row is None else (row["folder"], generation, row["best"])
            self.__m_row = row
            if known != self.__m_known:
                self.__m_known, self.__m_liked, self.__m_mark = known, None, ""
                if row is not None and TeacherRating.s_Is(row["spec"]):
                    self.__m_mark = LikedTeacherStore.s_Mark(Path(row["folder"]))
                elif row is not None:
                    place = "front runner" if generation < 0 else f"generation {generation:,}"
                    genome = EvolutionRunFolder(Path(row["folder"])).m_read_genome(generation)
                    self.__m_take(genome, f"{place} of {row['name']}")
            return self.__m_draw()
        except Exception:
            return False
        finally:
            pass

    def m_show_network(self, row: dict[str, Any] | None, genome: Any, origin: str) -> bool:
        """Bind to any network of a run; None when it was not kept."""
        try:
            self.__m_row, self.__m_known = row, (origin, id(genome))
            self.__m_liked, self.__m_mark = None, ""
            self.__m_take(genome, origin)
            return self.__m_draw()
        except Exception:
            return False
        finally:
            pass

    def __m_take(self, genome: Any, origin: str) -> bool:
        """Remember the network that a click would like."""
        try:
            if genome is None or self.__m_row is None:
                return False
            self.__m_liked = LikedNetwork(genome, origin, str(self.__m_row["folder"]))
            self.__m_mark = self.__m_liked.m_mark
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_marks(self) -> list[str]:
        """Return the marks of everything liked for this runner."""
        try:
            if self.__m_row is None:
                return []
            helper = TeacherRating.s_Is(self.__m_row["spec"])
            store = self.__m_teachers if helper else self.__m_likes
            return store.m_marks(self.__m_row["name"])
        except Exception:
            return []
        finally:
            pass

    def __m_draw(self) -> bool:
        """Show whether the network is liked, and how many others of its runner are."""
        try:
            marks = self.__m_marks()
            mine = self.__m_mark in marks
            self.__m_like.configure(
                text=self.LIKED if mine else self.LIKE,
                state="normal" if self.__m_mark else "disabled",
                fg_color=T.RAISED if mine else "transparent",
                text_color=T.SUCCESS if mine else T.TEXT,
            )
            if self.__m_row is not None and len(marks) > int(mine):
                name = self.__m_row["name"]
                self.__m_all.configure(text=f"Take back every like of {name} ({len(marks)})")
                self.__m_all.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
            else:
                self.__m_all.grid_remove()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_target(self) -> dict[str, Any]:
        """Return the runner of this name in the current round: a network may be an older one."""
        try:
            if self.__m_row is None:
                raise ValueError("No network is shown")
            name = self.__m_row["name"]
            rows = (row for _, group in self.__m_store.m_read_phases() for row in group)
            return next((row for row in rows if row["name"] == name), self.__m_row)
        except ValueError:
            raise
        finally:
            pass

    def m_press(self) -> bool:
        """Like the shown network, or take the like back."""
        try:
            if not self.__m_mark or self.__m_row is None:
                return False
            back = self.__m_mark in self.__m_marks()
            if self.__m_liked is None:
                self.__m_on_message(self.__m_press_teacher(self.__m_row, back))
                return self.__m_draw()
            row, liked = self.__m_target(), self.__m_liked
            if back:
                self.__m_likes.m_forget(row, liked.m_mark)
                text = f"Taken back. The network stays in {row['name']} only if it is good enough."
            elif self.__m_likes.m_like(row, liked):
                text = f"Liked: {row['name']} grows it now, the next round is built from it."
            else:
                text = "Liked: every NEAT and HYBRID run of the next round is built from it."
            self.__m_on_message(text)
            return self.__m_draw()
        except Exception as exc:
            return not self.__m_on_message(f"This did not work: {exc}")
        finally:
            pass

    def __m_press_teacher(self, row: dict[str, Any], back: bool) -> str:
        """Like a GRU or take that back; returns what to tell the user."""
        try:
            if back:
                self.__m_teachers.m_forget(row["name"], self.__m_mark)
                return "Taken back. The best GRU teaches HYBRID again."
            self.__m_teachers.m_like(row)
            return ("Liked: HYBRID runs that start from now on learn from this GRU, and new GRU "
                    "runs start from it.")
        except ValueError:
            raise
        finally:
            pass

    def m_forget_all(self) -> bool:
        """Take back every like of this runner."""
        try:
            row = self.__m_target()
            helper = TeacherRating.s_Is(row["spec"])
            count = (self.__m_teachers.m_forget(row["name"]) if helper
                     else self.__m_likes.m_forget(row))
            self.__m_on_message(f"{count} like(s) of {row['name']} taken back.")
            return self.__m_draw()
        except Exception as exc:
            return not self.__m_on_message(f"This did not work: {exc}")
        finally:
            pass
