"""The line at the bottom: what the picked network does right now."""

import time
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.models_page.utils import Models_Open
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ActivityBar:
    """It counts the seconds, so a long step looks different from one that hangs.

    A step that takes much longer than the last time is told in another colour. On the right is
    what the window itself has to say.
    """

    LONG: float = 3.0  # times as long as usual
    LONG_SECONDS: float = 60.0  # shorter ones are never suspicious
    SILENT_SECONDS: float = 180.0  # without a word from a training of an older version
    DONE: dict[str, str] = {
        ProgramProgress.MET: "all goals are reached", ProgramProgress.LIMIT: "it gave up",
        ProgramProgress.FAILED: "it failed", ProgramProgress.ONCE: "its round is over",
    }

    def __init__(self, parent: Any) -> None:
        """Build it; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_words, self.m_message = (
                ui.CTkLabel(self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED,
                            anchor=side, height=18) for side in ("w", "e"))
            self.m_words.grid(row=0, column=0, sticky="w")
            self.m_message.grid(row=0, column=1, sticky="e", padx=(20, 0))
            self.__m_shown: tuple[str, str] = ("", "")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ActivityBar: {exc}") from exc
        finally:
            pass

    def m_show(self, column: str, rows: list[dict[str, dict[str, Any]]], busy: bool) -> bool:
        """Say what a network does; busy: the round's process is at work."""
        try:
            shown = self.s_Words(column, rows, busy, time.time())
            if shown != self.__m_shown:
                self.__m_shown = shown
                self.m_words.configure(text=shown[0], text_color=shown[1])
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Words(
        column: str, rows: list[dict[str, dict[str, Any]]], busy: bool, now: float
    ) -> tuple[str, str]:
        """Return the line and its colour."""
        try:
            name = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
            _, row = Models_Open(column, rows)
            if not row:
                return f"{name}: not in the program", T.MUTED
            state, over = row["state"], row["over"]
            if state in SpecialistRound.AT_WORK and state != "paused":
                words, tone = ActivityBar.s_Work(row, now)
                return f"{name}: {words}", tone
            if state == "paused":
                return f"{name}: paused", T.WARNING
            if not busy:
                return f"{name}: nothing trains now", T.MUTED
            if over:
                why = ActivityBar.DONE.get(over, "done")
                return f"{name}: {why}, it waits for the others", T.MUTED
            if state in (SpecialistRound.AGAIN, SpecialistRound.WAITING):
                sounds = column in TrainingProgram.SOUNDS
                return (f"{name}: its next round starts as soon as a runner is free" if sounds
                        else f"{name}: waits for the networks it is made of"), T.MUTED
            return f"{name}: its training is started again", T.WARNING
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            return AppLog.s_Expected(exc, ("", T.MUTED))
        finally:
            pass

    @staticmethod
    def s_Work(row: dict[str, Any], now: float) -> tuple[str, str]:
        """Return what a training does and for how long, with a colour."""
        try:
            status, said = row["status"], RunActivity.s_Read(row["home"].m_path)
            if not said:  # it began before trainings told what they do
                silent = max(0.0, now - float(status.get("updated") or now))
                part = ""
                if "tested" in status and status.get("batches"):
                    part = f", {status['tested']} of {status['batches']} batches tested"
                tone = T.WARNING if silent > ActivityBar.SILENT_SECONDS else T.ACCENT_LIGHT
                return f"training{part} \u00b7 last news {ActivityBar.s_Time(silent)} ago", tone
            took, usual = max(0.0, now - said["since"]), said["usual"]
            words = f"{said['words']} \u00b7 {ActivityBar.s_Time(took)}"
            words += f", last time {ActivityBar.s_Time(usual)}" if usual else ""
            slow = took > ActivityBar.LONG_SECONDS and usual and took > ActivityBar.LONG * usual
            return words + (" \u00b7 slower than usual" if slow else ""), (
                T.WARNING if slow else T.ACCENT_LIGHT)
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, ("training", T.ACCENT_LIGHT))
        finally:
            pass

    @staticmethod
    def s_Time(seconds: float) -> str:
        """Return "35 s" or "2 min 05 s"."""
        try:
            minutes, rest = divmod(round(seconds), 60)
            return f"{minutes} min {rest:02d} s" if minutes else f"{rest} s"
        except (TypeError, ValueError, OverflowError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass
