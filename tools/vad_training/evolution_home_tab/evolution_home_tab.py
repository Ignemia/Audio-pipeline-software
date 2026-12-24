"""The first tab: how far everything is, which method leads, and the best network so far."""

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_bar import LikedBar
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating


class EvolutionHomeTab:
    """Tiles, phases and method comparison on the left; the best network on the right."""

    BEFORE: dict[str, str] = {"hybrid": "after GRU", "neat": "after HYBRID"}  # see RoundPipeline

    def __init__(
        self, parent: Any, store: EvolutionRunStore, scale: float,
        on_edit: Callable[[dict[str, Any], int], Any], on_message: Callable[[str], Any],
    ) -> None:
        """Build the page inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_clock: RoundClock = RoundClock(store)
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            side = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent", width=410)
            side.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
            side.grid_columnconfigure((0, 1), weight=1, uniform="tile")
            self.__m_tiles: dict[str, tuple[Any, Any]] = {}
            for index, title in enumerate(("Best rating", "Runs finished", "Work left",
                                           "Graphics card")):
                self.__m_tile(side, title, index)
            self.__m_phases: Any = self.__m_card(side, "Training phases", 2)
            self.__m_methods: Any = self.__m_card(side, "Best rating per method", 3)
            self.__m_ui.CTkLabel(
                side, justify="left", wraplength=390, font=T.s_Font(11), text_color=T.DIM,
                text="Rating: opening for voices only and naming their kind, by the rule in the "
                     "Rating tab. 100 is perfect. A GRU only teaches HYBRID: its score says how "
                     "much speech, whispers and singing it lets through. Work left: training "
                     "time of this round, at most what the Rounds tab says.",
            ).grid(row=4, column=0, columnspan=2, sticky="w", padx=4, pady=(8, 0))
            self.__m_rows: dict[str, tuple[Any, Any, Any]] = {}
            panel = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            panel.grid(row=0, column=1, sticky="nsew")
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(2, weight=1)
            self.__m_title: Any = self.__m_ui.CTkLabel(
                panel, text="", font=T.s_Font(17, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 0))
            self.__m_on_edit: Callable[[dict[str, Any], int], Any] = on_edit
            self.__m_editable: dict[str, Any] | None = None
            self.__m_likes: LikedBar = LikedBar(panel, store, self.__m_press_modify, on_message)
            self.__m_likes.m_frame.grid(
                row=0, column=1, rowspan=2, sticky="e", padx=16, pady=(12, 6)
            )
            self.__m_note: Any = self.__m_ui.CTkLabel(
                panel, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w"
            )
            self.__m_note.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
            self.__m_network: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_network.m_widget.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=2)
            self.__m_ui.CTkLabel(
                panel, font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                text="Blue raises, orange lowers \u00b7 thicker is stronger \u00b7 dashed looks "
                     "20 ms back \u00b7 dark has no effect \u00b7 hover to trace a neuron",
            ).grid(row=3, column=0, columnspan=2, sticky="ew", padx=18, pady=(6, 10))
            self.__m_drawn: Any = None
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvolutionHomeTab: {exc}") from exc
        finally:
            pass

    def __m_tile(self, side: Any, title: str, index: int) -> bool:
        """Create one tile with a big value."""
        try:
            tile = self.__m_ui.CTkFrame(
                side, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
            tile.grid(
                row=index // 2, column=index % 2, sticky="nsew",
                padx=(0, 6) if index % 2 == 0 else (6, 0), pady=(0, 12),
            )
            self.__m_ui.CTkLabel(
                tile, text=title, font=T.s_Font(11), text_color=T.MUTED, height=16
            ).pack(anchor="w", padx=14, pady=(10, 0))
            value = self.__m_ui.CTkLabel(
                tile, text="\u2013", font=T.s_Font(25, True), text_color=T.TEXT, height=34
            )
            value.pack(anchor="w", padx=14)
            note = self.__m_ui.CTkLabel(
                tile, text="", font=T.s_Font(11), text_color=T.MUTED, height=16
            )
            note.pack(anchor="w", padx=14, pady=(0, 10))
            self.__m_tiles[title] = (value, note)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_card(self, side: Any, title: str, row: int) -> Any:
        """Create a titled card and return the area for its rows."""
        try:
            card = self.__m_ui.CTkFrame(
                side, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
            card.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            card.grid_columnconfigure(0, weight=1)
            self.__m_ui.CTkLabel(
                card, text=title, font=T.s_Font(13, True), text_color=T.TEXT
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 2))
            area = self.__m_ui.CTkFrame(card, fg_color="transparent")
            area.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))
            area.grid_columnconfigure(1, weight=1)
            return area
        except Exception:
            raise
        finally:
            pass

    def __m_line(self, area: Any, key: str, name: str, share: float, text: str, tint: str) -> bool:
        """Create or update one row with a bar."""
        try:
            if key not in self.__m_rows:
                row = len([known for known in self.__m_rows if known[0] == key[0]])
                label = self.__m_ui.CTkLabel(
                    area, text=name, font=T.s_Font(12), text_color=T.TEXT, width=104, anchor="w"
                )
                bar = self.__m_ui.CTkProgressBar(area, height=8, fg_color=T.RAISED)
                value = self.__m_ui.CTkLabel(
                    area, text="", font=T.s_Font(12), text_color=T.MUTED, width=112, anchor="e"
                )
                label.grid(row=row, column=0, sticky="w")
                bar.grid(row=row, column=1, sticky="ew", padx=8)
                value.grid(row=row, column=2, sticky="e")
                self.__m_rows[key] = (label, bar, value)
            _, bar, value = self.__m_rows[key]
            bar.set(share)
            bar.configure(progress_color=tint)
            value.configure(text=text)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, phases: list[tuple[str, list[dict[str, Any]]]], gpu: tuple[str, str],
                  slots: dict[str, int], deadline: float, earlier: list[dict[str, Any]]) -> bool:
        """Show the current numbers and redraw the network when a better one appeared."""
        try:
            rows = [row for _, group in phases for row in group]
            done = sum(1 for row in rows if row["state"] == "finished")
            loads: dict[str, float] = {}
            for row in rows:
                kind = row["spec"].get("kind")
                if kind is not None:
                    loads[kind] = loads.get(kind, 0.0) + row["seconds_left"]
            times = {kind: load / max(1, slots.get(kind, 1)) for kind, load in loads.items()}
            times["gru"] = max(  # all GRUs train together: the longest one says when they end
                (row["seconds_left"] for row in rows if row["spec"].get("kind") == "gru"),
                default=0.0,
            )
            most = {part: 60.0 * minutes for part, minutes in self.__m_clock.m_get().items()}
            left = min(times.pop("gru", 0.0), most[RoundClock.GRU])  # GRU goes first
            left += min(max(times.values(), default=0.0), most[RoundClock.OTHERS])
            active = sum(1 for row in rows if row["state"] in ("running", "paused"))
            self.__m_set("Runs finished", f"{done} of {len(rows)}", f"{active} training now")
            note = f"with {sum(slots.values())} runners"
            if deadline and time.time() + left > deadline:
                clock = time.strftime("%H:%M", time.localtime(deadline))
                note = f"stops at {clock}, before all is done"
            self.__m_set("Work left", self.s_Duration(left), note)
            self.__m_set("Graphics card", *gpu)
            for name, group in phases:
                share = sum(row["progress"] for row in group) / max(1, len(group))
                over = sum(1 for row in group if row["state"] == "finished")
                tint = T.SUCCESS if over == len(group) else T.CYAN
                fresh = all(row["state"] == "waiting" for row in group)
                before = self.BEFORE.get(group[0]["spec"].get("kind", "")) if fresh else None
                text = f"{over} of {len(group)} \u00b7 {before or f'{share:.0%}'}"
                self.__m_line(self.__m_phases, "p" + name, name, share, text, tint)
            scored = [row for row in (*rows, *earlier) if row["rating"] is not None
                      and not TeacherRating.s_Is(row["spec"])]
            top = max(scored, key=lambda row: row["rating"], default=None)
            final = [row for row in earlier if not TeacherRating.s_Is(row["spec"])]
            for name, group in (*phases, ("Earlier rounds", final)):
                best = max([r["rating"] for r in group if r["rating"] is not None], default=None)
                share = 0.0 if best is None else max(0.0, (best - 0.5) / 0.5)
                helper = bool(group) and TeacherRating.s_Is(group[0]["spec"])
                text = "not yet" if best is None else f"{100 * best:.1f}"
                text = f"helper {text}" if helper and best is not None else text
                tint = T.SUCCESS if top is not None and best == top["rating"] else T.ACCENT
                self.__m_line(self.__m_methods, "m" + name, name, share, text, tint)
            neat = [row for row in scored if row["spec"].get("kind") == "neat"]
            best = max(neat, key=lambda row: row["rating"], default=None)
            other = best is not None and best is not top
            self.__m_editable = best
            self.__m_likes.m_show(top)
            self.__m_likes.m_edit.configure(
                state="disabled" if best is None else "normal",
                text=f"Modify network ({best['name']})" if best and other else "Modify network",
            )
            return self.__m_show_best(top)
        except Exception:
            return False
        finally:
            pass

    def __m_press_modify(self) -> bool:
        """Open the best NEAT network in the Design tab; GRU and HYBRID cannot be edited."""
        try:
            if self.__m_editable is None:
                return False
            self.__m_on_edit(self.__m_editable, -1)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_show_best(self, top: dict[str, Any] | None) -> bool:
        """Draw the leading network."""
        try:
            if top is None:
                self.__m_title.configure(text="Best network")
                self.__m_note.configure(text="Appears once the first run has results")
                return self.__m_network.m_show(None, "Press Start training to begin")
            self.__m_set("Best rating", f"{100 * top['rating']:.1f}", top["name"])
            mine = "kind" in top["spec"]
            origin = "" if mine else " (earlier round)"
            left = f" \u00b7 {top['left']}" if top.get("left") else ""  # the note has no room
            self.__m_title.configure(text=f"Best network: {top['name']}{origin}{left}")
            title = T.STATES.get(top["state"], ("", ""))[0]
            size, count = top.get("size"), ""
            if size:
                count = f" \u00b7 {size['neurons']:,} neurons, {size['links']:,} connections"
            self.__m_note.configure(
                text=f"{top['at']} \u00b7 {title} \u00b7 opening error "
                     f"{100 * (1.0 - top['auc']):.1f} % \u00b7 "
                     f"{TrainingRating.s_DescribeKinds(top['facts'])}{count}"
            )
            mark = (top["folder"], top["best"], top["rating"])
            if mark != self.__m_drawn:
                model = self.__m_store.m_read_model(Path(top["folder"]))
                if model is not None:
                    self.__m_network.m_show(Network_From_Model(model))
                    self.__m_drawn = mark
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_set(self, title: str, value: str, note: str) -> bool:
        """Update one tile."""
        try:
            self.__m_tiles[title][0].configure(text=value)
            self.__m_tiles[title][1].configure(text=note)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Duration(seconds: float) -> str:
        """Return "2 h 5 min" or "12 min"."""
        try:
            minutes = round(seconds / 60.0)
            if minutes < 1:
                return "done"
            hours, rest = divmod(minutes, 60)
            return f"{hours} h {rest} min" if hours else f"{rest} min"
        except Exception:
            return ""
        finally:
            pass
