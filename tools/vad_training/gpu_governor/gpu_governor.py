"""Keeps the training programs together below a share of the graphics card."""

import math
import os
import time
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.gpu_governor.utils import Governor_Open, Governor_Read
from tools.vad_training.gpu_priority import GpuPriority


class GpuGovernor:
    """Rests after each piece of work so that the card's total load stays at the limit.

    Every process reads the load of all of them and adjusts its own rest, so no process needs to
    know about the others. With a GpuPriority all but one step back further. Without an NVIDIA
    card nothing ever waits.
    """

    LIMIT: float = 0.80
    MARGIN: float = 0.03  # aim this far under the limit
    GAIN: float = 2.0
    INTERVAL: float = 0.5  # seconds between two readings of the load
    LOWEST: float = 0.02
    HIGHEST: float = 8.0
    LONGEST: float = 2.0  # seconds of one rest
    MEGABYTE: float = 1024.0 * 1024.0
    VARIABLE: str = "RESONANT_GPU_LIMIT"  # the queue hands the set limit to its runs
    PROMISED: float = 30.0  # seconds until a program that starts holds its memory

    def __init__(self, limit: float = 0.0) -> None:
        """Bind the limit and open the card, if there is one."""
        try:
            self.__m_limit: float = limit or float(os.environ.get(self.VARIABLE, self.LIMIT))
            self.__m_card: tuple[Any, ...] = Governor_Open()
            self.__m_factor: float = 1.0  # seconds of rest per second of work
            self.__m_read: float = float("-inf")
            self.__m_promises: list[tuple[float, float]] = []  # when they end, megabytes
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuGovernor") from exc
        finally:
            pass

    def m_set_limit(self, limit: float) -> float:
        """Take another limit, here and in programs started from now on."""
        try:
            self.__m_limit = min(0.95, max(0.2, limit))
            os.environ[self.VARIABLE] = str(self.__m_limit)
            return self.__m_limit
        except Exception:
            raise
        finally:
            pass

    def m_rest(self, worked: float) -> float:
        """Sleep after a piece of work that took so many seconds; returns the seconds slept."""
        slept = 0.0
        try:
            if not self.__m_card:
                return slept
            now = time.monotonic()
            if now - self.__m_read >= self.INTERVAL:
                self.__m_read = now
                aim = self.__m_limit - self.MARGIN - GpuPriority.s_StepBack()
                away = Governor_Read(self.__m_card)[0] - aim
                factor = self.__m_factor * math.exp(self.GAIN * away)
                self.__m_factor = min(self.HIGHEST, max(self.LOWEST, factor))
            slept = min(self.LONGEST, max(0.0, self.__m_factor * worked))
            time.sleep(slept)
            return slept
        except OSError as exc:
            return AppLog.s_Expected(exc, 0.0)
        finally:
            pass

    def m_load(self) -> tuple[float, float]:
        """Return the share of time the card is busy and the share of its memory in use."""
        try:
            if not self.__m_card:
                return 0.0, 0.0
            load, used, total = Governor_Read(self.__m_card)
            return load, used / total if total else 0.0
        except OSError as exc:
            return AppLog.s_Expected(exc, (0.0, 0.0))
        finally:
            pass

    def m_promise(self, megabytes: float) -> float:
        """Keep memory for a program that starts now; returns all that is kept.

        Its memory is not in use yet, so the next program would be let in as well.
        """
        try:
            now = time.monotonic()
            self.__m_promises = [known for known in self.__m_promises if known[0] > now]
            if megabytes > 0.0:
                self.__m_promises.append((now + self.PROMISED, megabytes))
            return sum(kept for _, kept in self.__m_promises)
        except Exception:
            raise
        finally:
            pass

    def m_room(self) -> float:
        """Return how many megabytes still fit under the limit; infinite without a card."""
        try:
            if not self.__m_card:
                return math.inf
            _, used, total = Governor_Read(self.__m_card)
            return (self.__m_limit * total - used) / self.MEGABYTE - self.m_promise(0.0)
        except OSError as exc:
            return AppLog.s_Expected(exc, math.inf)
        finally:
            pass

    def m_has_room(self, megabytes: float) -> bool:
        """True when so much more memory still fits under the limit."""
        try:
            return megabytes <= self.m_room()
        except Exception as exc:
            return AppLog.s_Handled(exc, True)
        finally:
            pass

    @staticmethod
    def s_Reserve(torch: Any, share: float) -> bool:
        """Cap this process's memory at a share of the card; False without CUDA."""
        try:
            if not torch.cuda.is_available():
                return False
            torch.cuda.set_per_process_memory_fraction(share)
            return True
        except (RuntimeError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
