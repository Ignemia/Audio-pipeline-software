"""What became of a column so far: curve over all rounds, generations, and the network."""

from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_assembler import NetworkAssembler
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.progress_chart import ProgressChart
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating


class StepProgress:
    """The curve belongs to the whole column, words, generations and drawing to the picked step."""

    HEADS: tuple[str, ...] = ("Nr.", "% right", "Neurons", "Links")
    CURVE: str = "Progress"
    NETWORK: str = "Network"
    SHOWN: int = 12  # generations in the list, newest first
    EMPTY: str = "The network appears here after its first result"

    def __init__(self, parent: Any, store: EvolutionRunStore, scale: float) -> None:
        """Build the panel inside parent."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_drawn: Any = None
            self.m_frame: Any = ui.CTkFrame(
                parent, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(2, weight=1)
            self.__m_title: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(14, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 0))
            self.__m_switch: Any = ui.CTkSegmentedButton(
                self.m_frame, values=[self.CURVE, self.NETWORK], command=self.m_turn, height=26,
                font=T.s_Font(12), fg_color=T.APP, unselected_color=T.APP,
                unselected_hover_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT,
            )
            self.__m_switch.set(self.CURVE)
            self.__m_switch.grid(row=0, column=1, sticky="e", padx=14, pady=(10, 0))
            self.__m_note: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w",
                justify="left",
            )
            self.__m_note.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16)
            self.__m_chart: ProgressChart = ProgressChart(self.m_frame, scale)
            self.__m_chart.m_widget.grid(row=2, column=0, sticky="nsew", padx=6, pady=(4, 10))
            self.__m_network: NetworkCanvas = NetworkCanvas(self.m_frame, scale)
            side = ui.CTkFrame(self.m_frame, fg_color="transparent")
            side.grid(row=2, column=1, sticky="ne", padx=(4, 14), pady=(4, 8))
            self.__m_lines: list[list[Any]] = []
            for line in range(self.SHOWN + 1):
                labels = []
                for column, head in enumerate(self.HEADS):
                    label = ui.CTkLabel(
                        side, text="" if line else head, height=17, width=52, font=T.s_Font(11),
                        text_color=T.TEXT if line else T.MUTED,
                    )
                    label.grid(row=line, column=column)
                    labels.append(label)
                self.__m_lines.append(labels)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize StepProgress: {exc}") from exc
        finally:
            pass

    def m_turn(self, name: str) -> bool:
        """Show the curve or the network; both have the whole place."""
        try:
            views = {self.CURVE: self.__m_chart.m_widget, self.NETWORK: self.__m_network.m_widget}
            for title, widget in views.items():
                if title == name:
                    widget.grid(row=2, column=0, sticky="nsew", padx=6, pady=(4, 10))
                else:
                    widget.grid_remove()
            self.__m_switch.set(name)
            return name in views
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Right(record: dict[str, Any]) -> float | None:
        """Return the share of right answers in a record of any method."""
        try:
            value = record.get("best_auc", record.get("dev_auc"))
            return None if value is None else float(value)
        except (TypeError, ValueError):
            return None
        finally:
            pass

    def __m_curve(
        self, program: TrainingProgram, rows: list[dict[str, dict[str, Any]]], column: str
    ) -> list[dict[str, Any]]:
        """Return every step of a column for the chart."""
        try:
            steps = []
            for number, planned in enumerate(program.m_rounds()):
                step = dict(planned).get(column)
                row = rows[number].get(column) if number < len(rows) else None
                if step is None:
                    continue
                step = row["step"] if row else step
                name, colour = T.METHODS[step.m_method.value]
                records = self.__m_store.m_read_history(Path(row["folder"])) if row else []
                values = [value for value in map(self.s_Right, records) if value is not None]
                steps.append({
                    "name": f"{number + 1} \u00b7 {name}", "colour": colour, "values": values,
                    "minutes": max(1.0, step.m_time()), "used": row["progress"] if row else 0.0,
                })
            return steps
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Describe(row: dict[str, Any], column: str) -> str:
        """Return what is known about the network of a step, in words."""
        try:
            facts, done = row["facts"], row["done_facts"] or {}
            words = [row["at"]]
            if row["state"] == "running" and row["left"]:
                words.append(row["left"])
            if done and "better" in done:
                words.append("the best so far when it ended" if done["better"]
                             else "not better than before, so it was not kept")
            if not facts:
                return " \u00b7 ".join(words)
            if column not in TrainingProgram.SOUNDS:
                words += [f"opening error {100 * facts['opening_error']:.1f} %",
                          TrainingRating.s_DescribeKinds(facts)]
                return " \u00b7 ".join(words)
            shares = [("its own sound", facts.get("open_speech"), False),
                      ("other voices refused", facts.get("open_others"), True),
                      ("noise refused", facts.get("open_noise"), True)]
            words += [f"{name} {1.0 - share if turned else share:.0%}"
                      for name, share, turned in shares if share is not None]
            exam = StepFolder.s_Json(row["home"].m_path.parent / NetworkAssembler.EXAM) or {}
            if exam.get("later") is not None and done:
                seconds = SpecialistExam.LATER_HOPS * N.HOP_MS / 1000.0
                words.append(f"best network, {seconds:g} s after a voice began: "
                             f"{exam['later']:.0%} right")
            return " \u00b7 ".join(words)
        except (KeyError, TypeError):
            return ""
        finally:
            pass

    def m_show(
        self, program: TrainingProgram, rows: list[dict[str, dict[str, Any]]], column: str,
        row: dict[str, Any] | None,
    ) -> bool:
        """Show a column, and in it the step whose row is given."""
        try:
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
            self.__m_title.configure(text=f"{title} over all rounds")
            self.__m_chart.m_show(self.__m_curve(program, rows, column))
            self.__m_note.configure(
                text=self.s_Describe(row, column) if row else "This step has not begun"
            )
            records = self.__m_store.m_read_history(Path(row["folder"])) if row else []
            self.__m_list(records)
            mark = (row["folder"], row["best"], row["done"], row["state"]) if row else None
            if mark == self.__m_drawn and mark is not None:
                return True
            self.__m_drawn = mark
            model = None
            if row is not None:
                small = Path(row["home"].m_path) / SoundTrainer.SMALL
                for folder in (small, Path(row["folder"])):
                    model = model or self.__m_store.m_read_model(folder)
            if model is None:
                self.__m_network.m_show(None, self.EMPTY)
            else:
                self.__m_network.m_show(Network_From_Model(model))
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_list(self, records: list[dict[str, Any]]) -> bool:
        """Fill the list of generations; green is one that was better than all before."""
        try:
            lines, best = [], -1.0
            for record in records:
                right = self.s_Right(record)
                better, best = (right or 0.0) > best, max(best, right or 0.0)
                number = record.get("step", int(record.get("generation", 0)) + 1)
                nodes = record.get("nodes")
                lines.append((better, (
                    f"{int(number)}", "" if right is None else f"{100.0 * right:.1f}",
                    "" if nodes is None else f"{int(nodes) - N.OUTPUT_COUNT}",
                    "" if "links" not in record else f"{int(record['links'])}",
                )))
            lines = lines[::-1][: self.SHOWN]
            for place, labels in enumerate(self.__m_lines[1:]):
                better, texts = lines[place] if place < len(lines) else (False, ("",) * 4)
                for column, (label, text) in enumerate(zip(labels, texts, strict=True)):
                    green = better and column == 1
                    label.configure(text=text, text_color=T.SUCCESS if green else T.TEXT)
            return True
        except Exception:
            raise
        finally:
            pass
