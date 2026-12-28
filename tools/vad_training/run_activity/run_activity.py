"""What a training does at this moment, for the window."""

import json
import re
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class RunActivity:
    """A training's process says it in one file of its folder, whenever it begins something else.

    The file holds the words, since when, and how long the same took the last time. Only one
    training runs in a process, so whoever works for it can say what it does. Without a training
    nothing is written.
    """

    FILE: str = "activity.json"
    __s_m_folder: Path | None = None
    __s_m_now: tuple[str, float] = ("", 0.0)
    __s_m_usual: dict[str, float] = {}

    @staticmethod
    def s_Begin(folder: Path | None) -> bool:
        """Name the training of this process; None: it has ended."""
        try:
            RunActivity.__s_m_folder = None if folder is None else Path(folder)
            RunActivity.__s_m_now, RunActivity.__s_m_usual = ("", 0.0), {}
            return folder is not None
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Kind(words: str) -> str:
        """Return what repeats in the words: batch 3 and batch 4 are the same."""
        try:
            return re.sub(r"[\d,.]+", "#", words)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Say(words: str) -> bool:
        """Say what begins now; the training goes on when that cannot be written."""
        try:
            folder, now = RunActivity.__s_m_folder, time.time()
            before, since = RunActivity.__s_m_now
            if folder is None or words == before:
                return False
            if before:
                RunActivity.__s_m_usual[RunActivity.s_Kind(before)] = round(now - since, 1)
            RunActivity.__s_m_now = words, now
            AppLog.s_Info(words, before=before, seconds=round(now - since, 1) if before else 0.0)
            usual = RunActivity.__s_m_usual.get(RunActivity.s_Kind(words))
            page = {"words": words, "since": now, "usual": usual}
            EvolutionRunFolder.s_Write(folder / RunActivity.FILE, json.dumps(page).encode("utf-8"))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Read(folder: Path) -> dict[str, Any]:
        """Return what a training said last; empty when it never did."""
        try:
            page = dict(json.loads(EvolutionRunFolder.s_Read(Path(folder) / RunActivity.FILE)))
            return {"words": str(page["words"]), "since": float(page["since"]),
                    "usual": page.get("usual")}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass
