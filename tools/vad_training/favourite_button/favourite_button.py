"""The button that makes the drawn network a favourite."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.favourite_networks import FavouriteNetworks
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class FavouriteButton:
    """One click likes the drawn network, a second one takes that back. Next to it stands what
    that does. It is away when nothing that can breed is drawn: a GRU, or a joined network.
    """

    LIKE: str = "\u2665 I like this one"
    LIKED: str = "\u2665 Liked"
    WORKS: str = "breeds in every round"
    NOW: str = "breeds from the next generation on"
    NEXT: str = "breeds from the next round on"
    BACK: str = "taken back"

    def __init__(self, parent: Any, special: SpecialistRound, on_change: Callable[[], Any]) -> None:
        """Build it; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_special: SpecialistRound = special
            self.__m_store: FavouriteNetworks = FavouriteNetworks(special.m_root)
            self.__m_on_change: Callable[[], Any] = on_change
            self.__m_column: str = ""
            self.__m_liked: LikedNetwork | None = None
            self.__m_told: str = ""
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_text: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="e")
            self.m_text.grid(row=0, column=0, sticky="e", padx=(0, 10))
            self.m_button: Any = ui.CTkButton(
                self.m_frame, text=self.LIKE, command=self.m_press, height=28, width=124,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER)
            self.m_button.grid(row=0, column=1, sticky="e")
            self.m_button.grid_remove()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FavouriteButton: {exc}") from exc
        finally:
            pass

    def m_show(self, column: str, network: Any, origin: str = "", folder: str = "") -> bool:
        """Follow the network that is drawn; origin says in words where it is from."""
        try:
            fits = column in TrainingProgram.SOUNDS and hasattr(network, "connections")
            liked = LikedNetwork(network, origin, folder) if fits else None
            before = self.__m_liked and (self.__m_column, self.__m_liked.m_mark)
            if before != (liked and (column, liked.m_mark)):
                self.__m_told = ""
            self.__m_column, self.__m_liked = column, liked
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show whether it is a favourite now; it may have gone with a start over."""
        try:
            liked = self.__m_liked
            if liked is None:
                self.m_text.configure(text="")
                return bool(self.m_button.grid_remove())
            mine = liked.m_mark in self.__m_store.m_marks(self.__m_column)
            self.m_button.configure(text=self.LIKED if mine else self.LIKE,
                                    text_color=T.SUCCESS if mine else T.TEXT)
            self.m_text.configure(text=self.__m_told or (self.WORKS if mine else ""))
            self.m_button.grid()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_press(self) -> bool:
        """Like the network, or take that back."""
        try:
            liked, store, column = self.__m_liked, self.__m_store, self.__m_column
            if liked is None:
                return False
            program = self.__m_special.m_folder()
            if liked.m_mark in store.m_marks(column):
                store.m_forget(column, liked.m_mark, program)
                self.__m_told = self.BACK
            else:
                now = store.m_like(column, liked, program) and self.__m_special.m_is_active()
                self.__m_told = self.NOW if now else self.NEXT
            self.m_refresh()
            self.__m_on_change()
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_text.configure(text=f"This did not work: {exc}")
            return False
        finally:
            pass
