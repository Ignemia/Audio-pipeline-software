"""Parent side of the Inworld engine: a child process exchanging one 20 ms block at a time."""

import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import IO

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import GpuSchedulingPriority, InworldRuntimeLocator, SharedHopChannel
from src.dsp_inference import InferenceConstants as C
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class InworldEngine(DenoiseEngine):
    """Pairs hops into 20 ms blocks, which adds one hop of delay.

    Late or missing replies return False; the caller plays its fail policy and keeps this engine.
    """

    STOP_TIMEOUT_S: float = 2.0
    LOG_TAIL_BYTES: int = 400

    def __init__(
        self,
        locator: InworldRuntimeLocator | None = None,
        child_script: str | None = None,
        python_path: str | None = None,
        block_timeout_ms: float = C.INWORLD_BLOCK_TIMEOUT_MS,
        start_timeout_s: float = C.INWORLD_START_TIMEOUT_S,
        cuda_index: int = -1,
    ) -> None:
        """child_script and python_path replace the real process in tests.

        cuda_index is the NVIDIA card to use, counted in bus order; -1 is NVIDIA's own choice.
        """
        try:
            self.__m_locator: InworldRuntimeLocator = locator or InworldRuntimeLocator()
            default = Path(__file__).resolve().parents[3] / "dsp_inference" / "inworld_child_main"
            self.__m_script: str = child_script or str(default / "__init__.py")
            self.__m_python: str | None = python_path
            self.__m_cuda_index: int = cuda_index
            self.__m_block_timeout_ms: float = block_timeout_ms
            self.__m_start_timeout_s: float = start_timeout_s
            self.__m_channel: SharedHopChannel = SharedHopChannel(C.INWORLD_BLOCK_SAMPLES)
            self.__m_block_in: np.ndarray = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            self.__m_block_out: np.ndarray = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            self.__m_second_half: bool = False
            self.__m_block_ok: bool = True
            self.__m_process: subprocess.Popen | None = None
            self.__m_log: IO[bytes] | None = None
            self.__m_delay: int = 0
            self.__m_child_pid: int = 0
            self.__m_gpu_process: int | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldEngine") from exc
        finally:
            pass

    def __m_python_path(self) -> ServiceResult[str]:
        """Return the interpreter, or why Inworld cannot run."""
        try:
            if self.__m_python:
                return ServiceResult.s_Ok(self.__m_python, "")
            report = self.__m_locator.m_probe().m_get_data() or {}
            if not report.get("installed"):
                reason = str(report.get("reason", C.MSG_INWORLD_NOT_INSTALLED))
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
            data = Path(self.__m_log.name).read_bytes()[-self.LOG_TAIL_BYTES :]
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
            self.__m_log = open(log_dir / C.INWORLD_LOG_FILE, "wb")  # noqa: SIM115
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
            while self.__m_channel.m_get_status() == SharedHopChannel.STATUS_STARTING:
                if self.__m_process.poll() is not None or time.perf_counter() > deadline:
                    break
                time.sleep(0.02)
            if self.__m_channel.m_get_status() != SharedHopChannel.STATUS_READY:
                reason = f"{C.MSG_INWORLD_START_FAILED}: {self.__m_log_tail()}"
                self.m_close()
                return ServiceResult.s_Err(reason, StatusCode.ERROR, False)
            self.__m_delay = self.__m_channel.m_get_delay_samples()
            self.__m_child_pid = self.__m_channel.m_get_child_pid()
            self.__m_gpu_process = GpuSchedulingPriority.s_OpenProcess(self.__m_child_pid)
            self.m_reset()
            return ServiceResult.s_Ok(True, C.MSG_INWORLD_READY)
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(
                f"{C.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while the child runs."""
        try:
            return self.__m_process is not None and self.__m_process.poll() is None
        except Exception:
            return False
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Collect two hops, exchange them as one block, return the cleaned hops one by one."""
        try:
            if not self.m_is_alive():
                return False
            hop = C.HOP_SAMPLES
            if not self.__m_second_half:
                self.__m_block_in[:hop] = hop_in
                hop_out[:] = self.__m_block_out[hop:]
                self.__m_second_half = True
                return self.__m_block_ok
            self.__m_block_in[hop:] = hop_in
            self.__m_second_half = False
            self.__m_block_ok = self.__m_channel.m_exchange(
                self.__m_block_in, self.__m_block_out, self.__m_block_timeout_ms
            )
            hop_out[:] = self.__m_block_out[:hop]
            return self.__m_block_ok
        except Exception:
            return False
        finally:
            pass

    def m_get_start_p99_ms(self) -> float:
        """Return how fast the child was at start-up (reported, never a reason to refuse)."""
        try:
            return self.__m_channel.m_get_start_p99_ms()
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_period_ms(self) -> float:
        """Return 20 ms: two hops are cleaned together."""
        try:
            return DenoiseConstants.INWORLD_BLOCK_MS
        except Exception:
            return 0.0
        finally:
            pass

    def m_uses_gpu(self) -> bool:
        """Return True: Inworld needs an NVIDIA card."""
        try:
            return True
        except Exception:
            return True
        finally:
            pass

    def m_get_process_handle(self) -> int | None:
        """Return the process that uses the card (None while it does not run)."""
        try:
            return self.__m_gpu_process
        except Exception:
            return None
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the child's stream delay plus the hop spent on pairing."""
        try:
            return self.__m_delay + C.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Worker thread: get a fresh stream from the child and wait until it is ready."""
        try:
            self.__m_second_half = False
            self.__m_block_ok = True
            self.__m_block_out.fill(0.0)
            return self.__m_channel.m_request_reset() and self.__m_channel.m_wait_for_reset(
                C.INWORLD_RESET_TIMEOUT_MS
            )
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Stop the child (kill it after two seconds) and release the channel."""
        try:
            if self.__m_process is not None:
                self.__m_channel.m_request_stop()
                try:
                    self.__m_process.wait(timeout=self.STOP_TIMEOUT_S)
                except subprocess.TimeoutExpired:
                    if self.__m_child_pid > 0:
                        os.kill(self.__m_child_pid, signal.SIGTERM)  # a hung child behind it
                    self.__m_process.kill()
                    self.__m_process.wait(timeout=self.STOP_TIMEOUT_S)
                self.__m_process = None
            if self.__m_gpu_process is not None:
                GpuSchedulingPriority.s_CloseProcess(self.__m_gpu_process)
                self.__m_gpu_process = None
            if self.__m_log is not None:
                self.__m_log.close()
                self.__m_log = None
            return self.__m_channel.m_close()
        except Exception:
            return False
        finally:
            pass
