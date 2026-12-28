"""What the networks that somebody looked at reach."""

import hashlib
import multiprocessing
import pickle
from concurrent.futures import Future, ProcessPoolExecutor
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_meter import NetworkMeter


class MeasuredNetworks:
    """Has them measured one by one in another process, so the window never waits.

    The process begins with the first network that is asked for. Only the newest one that is asked
    for waits: nobody looks at the others any more.
    """

    PROBLEM: str = "problem"  # in an answer: why there is none

    def __init__(self, data_dir: Path) -> None:
        """Bind the folder with the scenes."""
        try:
            self.__m_data: Path = Path(data_dir).resolve()
            self.__m_known: dict[str, dict[str, Any]] = {}
            self.__m_asked: dict[str, Future[dict[str, Any]]] = {}
            self.__m_pool: ProcessPoolExecutor | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize MeasuredNetworks") from exc
        finally:
            pass

    def m_get(self, folder: Path, column: str, network: Any) -> dict[str, Any] | None:
        """Return what NetworkMeter measured, or a PROBLEM; None while it is measured.

        network is a genome, or the file with the values of a GRU.
        """
        try:
            gru = network if isinstance(network, Path) else None
            content = str(gru).encode("utf-8") if gru else pickle.dumps(network)
            own = (Path(folder) / MethodHandover.MODEL).is_file()  # its own scale is known
            name = hashlib.sha256(f"{folder} {column} {own}".encode() + content).hexdigest()
            self.__m_collect()
            if name in self.__m_known:
                return self.__m_known[name]
            if name not in self.__m_asked:
                self.__m_ask(name, {
                    "data": str(self.__m_data), "folder": str(folder), "column": column,
                    "gru": str(gru) if gru else "", "network": b"" if gru else content})
            return None
        except Exception as exc:
            return AppLog.s_Handled(exc, {self.PROBLEM: str(exc)})
        finally:
            pass

    def __m_ask(self, name: str, task: dict[str, Any]) -> bool:
        """Hand a network over; those that still wait are dropped."""
        try:
            for other in [one for one, waits in self.__m_asked.items() if waits.cancel()]:
                del self.__m_asked[other]
            if self.__m_pool is None:
                self.__m_pool = ProcessPoolExecutor(
                    1, multiprocessing.get_context("spawn"), NetworkMeter.s_Begin)
            self.__m_asked[name] = self.__m_pool.submit(NetworkMeter.s_Measure, task)
            return True
        except Exception:
            self.m_close()  # the process has ended: the next one that is asked for begins another
            raise
        finally:
            pass

    def __m_collect(self) -> bool:
        """Take over what is ready."""
        try:
            ready = [name for name, waits in self.__m_asked.items() if waits.done()]
            for name in ready:
                waits = self.__m_asked.pop(name)
                problem = waits.exception()
                self.__m_known[name] = (
                    waits.result() if problem is None else {self.PROBLEM: str(problem)})
            return bool(ready)
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """End the process."""
        try:
            pool, self.__m_pool = self.__m_pool, None
            self.__m_asked.clear()
            if pool is not None:
                pool.shutdown(wait=False, cancel_futures=True)
            return pool is not None
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
