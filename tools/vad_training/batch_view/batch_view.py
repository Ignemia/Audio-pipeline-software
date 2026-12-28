"""The batches of a training: how far each is, its generations, and its best networks."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.batch_log import BatchLog
from tools.vad_training.batch_view.utils import (
    Batch_Generations,
    Batch_Lines,
    Batch_Past,
)
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.torch_module_host import TorchModuleHost


class BatchView:
    """Above all batches, below the generations of the picked one. A click draws the network."""

    BATCHES: tuple[tuple[str, int], ...] = (
        ("Batch", 40), ("Now", 56), ("Best", 50), ("Gen", 36), ("Size", 70),
    )
    GENERATIONS: tuple[tuple[str, int], ...] = (
        ("Gen", 46), ("Error", 56), ("Size", 80), ("", 66),
    )
    NONE: str = "This training has no batches: only NEAT splits its generations."
    OWN: str = "Each batch has sounds of its own, so compare a batch only with itself."

    def __init__(self, parent: Any, on_pick: Callable[[int, int], Any]) -> None:
        """Build both lists; on_pick gets the batch, from 0, and the generation."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_pick: Callable[[int, int], Any] = on_pick
            self.__m_key: str = ""
            self.__m_batch: int = -1
            self.__m_generation: int = -1
            self.__m_past: list[list[dict[str, Any]]] = []
            self.__m_kept: tuple[Any, list[dict[str, Any]]] = (None, [])
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=3, uniform="lists")
            look = {"font": T.s_Font(11), "text_color": T.MUTED, "anchor": "w",
                    "justify": "left", "wraplength": 270}
            self.m_words: Any = ui.CTkLabel(self.m_frame, text="", **look)
            self.m_words.grid(row=0, column=0, sticky="ew", pady=(0, 4))
            self.m_batches: PickList = PickList(self.m_frame, self.BATCHES, self.__m_pick)
            self.m_batches.m_frame.grid(row=1, column=0, sticky="nsew")
            self.m_title: Any = ui.CTkLabel(self.m_frame, text="", **look)
            self.m_title.grid(row=2, column=0, sticky="ew", pady=(8, 4))
            self.m_generations: PickList = PickList(
                self.m_frame, self.GENERATIONS, self.__m_pick_generation)
            self.m_generations.m_frame.grid(row=3, column=0, sticky="nsew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize BatchView: {exc}") from exc
        finally:
            pass

    def __m_pages(self, folder: Path, number: int) -> list[dict[str, Any]]:
        """Return the batches of the generation that is tested; read only when they changed."""
        try:
            path = BatchLog.s_Path(folder, number)
            mark = (str(path), path.stat().st_mtime_ns)
            if mark != self.__m_kept[0]:
                self.__m_kept = mark, BatchLog.s_Read(folder, number)
            return self.__m_kept[1]
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_show(
        self, folder: Path, records: list[dict[str, Any]], status: dict[str, Any], works: bool
    ) -> bool:
        """Show the batches of a training as they stand."""
        try:
            if self.__m_key != str(folder):
                self.__m_key, self.__m_batch, self.__m_generation = str(folder), -1, -1
            last = records[-1] if records else {}
            done = int(last.get("generation", -1))
            count = len(last.get("batches") or []) or int(status.get("batches", 0))
            if count == 0:
                self.m_words.configure(text=self.NONE)
                self.m_title.configure(text="")
                self.m_generations.m_frame.grid_remove()
                return self.m_batches.m_show([]) and self.m_generations.m_show([])
            number = int(status.get("generation", done))
            testing = works and number > done
            number = number if testing else done
            pages = self.__m_pages(folder, number) if testing else []
            tested = max(len(pages), int(status.get("tested", 0))) if testing else count
            self.__m_past = [Batch_Past(records, pages, number, batch) for batch in range(count)]
            self.m_words.configure(text=(
                f"Generation {number:,}: {min(tested, count)} of {count} batches tested. "
                if testing else f"Generation {done:,} is complete. ") + self.OWN)
            self.m_batches.m_show(Batch_Lines(self.__m_past, number, tested, testing),
                                  str(self.__m_batch) if self.__m_batch >= 0 else "")
            return self.__m_show_generations()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_show_generations(self) -> bool:
        """Show the generations of the picked batch."""
        try:
            picked = 0 <= self.__m_batch < len(self.__m_past)
            if picked:
                self.m_generations.m_frame.grid(row=3, column=0, sticky="nsew")
                self.m_frame.grid_rowconfigure(3, weight=2, uniform="lists")
            else:
                self.m_generations.m_frame.grid_remove()
                self.m_frame.grid_rowconfigure(3, weight=0, uniform="")
            self.m_title.configure(text=f"Generations of batch {self.__m_batch + 1}" if picked
                                   else "Click a batch to see its generations and networks.")
            return self.m_generations.m_show(
                Batch_Generations(self.__m_past[self.__m_batch]) if picked else [],
                str(self.__m_generation) if self.__m_generation >= 0 else "")
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_pick(self, key: str) -> bool:
        """A batch was clicked: draw its best network so far."""
        try:
            self.__m_batch = int(key)
            known = self.__m_past[self.__m_batch]
            best = min(known, key=lambda one: one["error"], default=None)
            self.__m_generation = -1 if best is None else best["at"]
            self.__m_show_generations()
            return best is not None and bool(self.__m_on_pick(self.__m_batch, best["at"]))
        except (IndexError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def __m_pick_generation(self, key: str) -> bool:
        """A generation of the batch was clicked: draw the best network it had there."""
        try:
            self.__m_generation = int(key)
            return bool(self.__m_on_pick(self.__m_batch, self.__m_generation))
        except ValueError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_clear(self) -> bool:
        """Another network is drawn: nothing here is picked any more, the batch stays open."""
        try:
            self.__m_generation = -1
            return self.__m_show_generations()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
