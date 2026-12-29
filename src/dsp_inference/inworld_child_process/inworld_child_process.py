"""Parent side of the Inworld process: start it, exchange blocks with it, end it."""

import contextlib
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import IO

import numpy as np

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_inference.enums import HopChannelStatus
from src.dsp_inference.hop_channel_parent import HopChannelParent
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_runtime_locator import InworldRuntimeLocator
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState
from src.win32 import ProcessHandle


class InworldChildProcess:
    """One child on an NVIDIA card, with its channel, its log and its process handle."""

    def __init__(
        self,
        locator: InworldRuntimeLocator | None = None,
        child_script: str | None = None,
        python_path: str | None = None,
        start_timeout_s: float = InferenceConstants.INWORLD_START_TIMEOUT_S,
        cuda_index: int = InferenceConstants.CUDA_INDEX_UNKNOWN,
    ) -> None:
        """child_script and python_path replace the real process in tests.

        cuda_index is the NVIDIA card to use, counted in bus order; -1 is NVIDIA's own choice.
        """
        try:
            self.__m_locator: InworldRuntimeLocator = locator or InworldRuntimeLocator()
            self.__m_script: str = child_script or InworldRuntimeLocator.s_ChildScript()
            self.__m_python: str | None = python_path
            self.__m_cuda_index: int = cuda_index
            self.__m_start_timeout_s: float = start_timeout_s
            self.__m_channel: HopChannelParent = HopChannelParent(
                InferenceConstants.INWORLD_BLOCK_SAMPLES
            )
            self.__m_process: subprocess.Popen | None = None
            self.__m_log: IO[bytes] | None = None
            self.__m_delay: int = 0
            self.__m_child_pid: int = 0
            self.__m_gpu_process: ProcessHandle | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldChildProcess") from exc
        finally:
            pass

    def __m_python_path(self) -> ServiceResult[str]:
        """Return the interpreter, or why Inworld cannot run."""
        try:
            if self.__m_python:
                return ServiceResult.s_Ok(self.__m_python, "")
            report = self.__m_locator.m_probe().m_get_data() or InworldRuntimeState()
            if not report.m_installed:
                reason = report.m_reason or InferenceConstants.MSG_INWORLD_NOT_INSTALLED
                return ServiceResult.s_Err(reason, StatusCode.ERROR, "")
            return ServiceResult.s_Ok(str(self.__m_locator.m_python_path()), "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, "")
        finally:
            pass

    def __m_log_tail(self) -> str:
        """Return the last words of the child."""
        try:
            if self.__m_log is None:
                return ""
            self.__m_log.flush()
            tail_bytes = InferenceConstants.INWORLD_LOG_TAIL_BYTES
            data = Path(self.__m_log.name).read_bytes()[-tail_bytes:]
            lines = data.decode("utf-8", "replace").strip().splitlines()
            return lines[-1] if lines else ""
        except Exception:
            return ""
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Spawn the child and wait until it is warm (the first start compiles kernels)."""
        try:
            found = self.__m_python_path()
            if found.m_is_err():
                return ServiceResult.s_Err(found.m_get_message(), StatusCode.ERROR, False)
            created = self.__m_channel.m_create()
            if created.m_is_err():
                return ServiceResult.s_Err(created.m_get_message(), StatusCode.ERROR, False)
            log_dir = self.__m_locator.m_get_dir()
            log_dir = log_dir if log_dir.is_dir() else Path(tempfile.gettempdir())
            # Held open for the child's lifetime and closed in m_close.
            self.__m_log = open(log_dir / InferenceConstants.INWORLD_LOG_FILE, "wb")  # noqa: SIM115
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            self.__m_process = subprocess.Popen(
                [
                    str(found.m_get_data()),
                    self.__m_script,
                    str(created.m_get_data()),
                    str(os.getpid()),
                ],
                env=self.__m_locator.m_child_environment(self.__m_cuda_index),
                stdout=self.__m_log,
                stderr=subprocess.STDOUT,
                creationflags=flags,
            )
            deadline = time.perf_counter() + self.__m_start_timeout_s
            while self.__m_channel.m_get_status() == HopChannelStatus.STARTING:
                if self.__m_process.poll() is not None or time.perf_counter() > deadline:
                    break
                time.sleep(InferenceConstants.INWORLD_START_POLL_S)
            if self.__m_channel.m_get_status() != HopChannelStatus.READY:
                reason = f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {self.__m_log_tail()}"
                self.m_close()
                return ServiceResult.s_Err(reason, StatusCode.ERROR, False)
            self.__m_delay = self.__m_channel.m_get_delay_samples()
            self.__m_child_pid = self.__m_channel.m_get_child_pid()
            self.__m_gpu_process = ProcessHandle(
                self.__m_child_pid, ProcessHandle.ACCESS_SET_AND_QUERY
            )
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_INWORLD_READY)
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while the child runs and answers.

        One that reported a failure takes a while to end, and must be restarted at once.
        """
        try:
            if self.__m_process is None or self.__m_process.poll() is not None:
                return False
            return self.__m_channel.m_get_status() == HopChannelStatus.READY
        except Exception:
            return False
        finally:
            pass

    def m_exchange(self, block_in: np.ndarray, block_out: np.ndarray, timeout_ms: float) -> bool:
        """Send one block to the child and wait for the clean one."""
        try:
            return self.__m_channel.m_exchange(block_in, block_out, timeout_ms)
        except Exception:
            return False
        finally:
            pass

    def m_reset_stream(self) -> bool:
        """Worker thread: get a fresh stream from the child and wait until it is ready."""
        try:
            return self.__m_channel.m_request_reset() and self.__m_channel.m_wait_for_reset(
                InferenceConstants.INWORLD_RESET_TIMEOUT_MS
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the child's stream delay."""
        try:
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def m_get_process_handle(self) -> ServiceResult[int]:
        """Return the process that uses the card; an error while there is none to change."""
        try:
            handle = self.__m_gpu_process.m_get_value() if self.__m_gpu_process else None
            if handle is None:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_PRIORITY_REFUSED, StatusCode.ERROR
                )
            return ServiceResult.s_Ok(handle, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def __m_end_process(self) -> bool:
        """Ask the child to stop, then end it by force; False when it still runs."""
        try:
            if self.__m_process is None:
                return True
            self.__m_channel.m_request_stop()
            if self.__m_wait_for_end():
                return True
            DspLog.s_Warning(InferenceConstants.MSG_INWORLD_HUNG, InferenceConstants.LOG_COMPONENT)
            with contextlib.suppress(OSError):  # it may have ended just now
                if self.__m_child_pid > 0:
                    os.kill(self.__m_child_pid, signal.SIGTERM)  # a hung child behind it
            with contextlib.suppress(OSError):
                self.__m_process.kill()
            if self.__m_wait_for_end():
                return True
            DspLog.s_Error(
                InferenceConstants.MSG_INWORLD_NOT_ENDED, InferenceConstants.LOG_COMPONENT
            )
            return False
        except Exception as exc:
            DspLog.s_Error(
                InferenceConstants.MSG_INWORLD_NOT_ENDED, InferenceConstants.LOG_COMPONENT, exc=exc
            )
            return False
        finally:
            pass

    def __m_wait_for_end(self) -> bool:
        """Wait two seconds for the child; False when it still runs."""
        try:
            if self.__m_process is not None:
                self.__m_process.wait(timeout=InferenceConstants.INWORLD_STOP_TIMEOUT_S)
            return True
        except subprocess.TimeoutExpired:
            return False
        except OSError as exc:
            raise RuntimeError("Waiting for the Inworld process failed") from exc
        finally:
            pass

    def m_close(self) -> bool:
        """Stop the child (kill it after two seconds) and release the channel.

        Log, handle and shared memory are released even when the child cannot be ended (False).
        """
        try:
            ended = self.__m_end_process()
            self.__m_process = None
            self.__m_child_pid = 0  # Windows reuses ids; a later child reports its own
            if self.__m_gpu_process is not None:
                self.__m_gpu_process.m_close()
                self.__m_gpu_process = None
            if self.__m_log is not None:
                self.__m_log.close()
                self.__m_log = None
            return self.__m_channel.m_close() and ended
        except Exception:
            return False
        finally:
            pass
