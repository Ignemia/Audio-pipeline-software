"""One-hop request and reply between two processes: shared memory plus two named events.

Windows only (the Inworld engine it serves is Windows with an NVIDIA card). The parent creates the
channel; the child attaches by name, answers one hop at a time and exits when the parent dies.
"""

import ctypes
import math
import os
import sys
import time
import uuid
from multiprocessing import shared_memory
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import ProcessHandle


class SharedHopChannel:
    """Header words, then the input hop, then the output hop."""

    STATUS_STARTING: int = 0
    STATUS_READY: int = 1
    STATUS_FAILED: int = 2
    STATUS_STOP: int = 3
    WORD_STATUS: int = 0
    WORD_REQUEST: int = 1
    WORD_REPLY: int = 2
    WORD_DELAY: int = 3
    WORD_RESET: int = 4
    WORD_CHILD_PID: int = 5
    WORD_RESET_DONE: int = 6
    HEADER_WORDS: int = 7
    HEADER_BYTES: int = HEADER_WORDS * np.dtype(np.int64).itemsize
    SAMPLE_BYTES: int = np.dtype(np.float32).itemsize
    WAIT_SIGNALLED: int = 0
    WAIT_PARENT_EXITED: int = 1  # the second handle the child waits on
    INFINITE: int = 0xFFFFFFFF
    EVENT_ACCESS: int = 0x001F0003

    def __init__(self, hop_size: int = InferenceConstants.HOP_SAMPLES) -> None:
        """Start unopened."""
        try:
            self.__m_hop: int = hop_size
            self.__m_name: str = ""
            self.__m_memory: shared_memory.SharedMemory | None = None
            self.__m_owner: bool = False
            self.__m_words: np.ndarray = np.zeros(self.HEADER_WORDS, np.int64)
            self.__m_input: np.ndarray = np.zeros(hop_size, np.float32)
            self.__m_output: np.ndarray = np.zeros(hop_size, np.float32)
            self.__m_request: Any = None
            self.__m_reply: Any = None
            self.__m_kernel: Any = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize SharedHopChannel") from exc
        finally:
            pass

    @staticmethod
    def s_IsSupported() -> bool:
        """Return True where named events exist."""
        try:
            return sys.platform == "win32"
        except Exception:
            return False
        finally:
            pass

    def __m_load_kernel(self) -> Any:
        """Return kernel32 with the handle-returning signatures set."""
        try:
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            handle = ctypes.c_void_p
            kernel.CreateEventW.restype = handle
            kernel.CreateEventW.argtypes = [handle, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
            kernel.OpenEventW.restype = handle
            kernel.OpenEventW.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_wchar_p]
            kernel.SetEvent.argtypes = [handle]
            kernel.CloseHandle.argtypes = [handle]
            kernel.WaitForSingleObject.argtypes = [handle, ctypes.c_uint]
            kernel.WaitForMultipleObjects.argtypes = [
                ctypes.c_uint,
                ctypes.POINTER(handle),
                ctypes.c_int,
                ctypes.c_uint,
            ]
            return kernel
        except Exception as exc:
            raise RuntimeError("kernel32 is unavailable") from exc
        finally:
            pass

    def __m_map(self, memory: shared_memory.SharedMemory) -> bool:
        """Point the views at the shared block."""
        try:
            header = self.HEADER_BYTES
            size = self.__m_hop * self.SAMPLE_BYTES
            self.__m_memory = memory
            self.__m_words = np.ndarray(self.HEADER_WORDS, np.int64, memory.buf, 0)
            self.__m_input = np.ndarray(self.__m_hop, np.float32, memory.buf, header)
            self.__m_output = np.ndarray(self.__m_hop, np.float32, memory.buf, header + size)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_create(self) -> ServiceResult[str]:
        """Parent: create the memory and events; data is the channel name."""
        try:
            if not SharedHopChannel.s_IsSupported():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_UNSUPPORTED, StatusCode.ERROR, ""
                )
            self.__m_kernel = self.__m_load_kernel()
            self.__m_name = f"{InferenceConstants.CHANNEL_NAME_PREFIX}{uuid.uuid4().hex}"
            size = self.HEADER_BYTES + 2 * self.__m_hop * self.SAMPLE_BYTES
            memory = shared_memory.SharedMemory(self.__m_name, create=True, size=size)
            self.__m_owner = True
            if not self.__m_map(memory):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, ""
                )
            self.__m_words.fill(0)
            request_name = self.__m_name + InferenceConstants.CHANNEL_REQUEST_SUFFIX
            reply_name = self.__m_name + InferenceConstants.CHANNEL_REPLY_SUFFIX
            self.__m_request = self.__m_kernel.CreateEventW(None, 0, 0, request_name)
            self.__m_reply = self.__m_kernel.CreateEventW(None, 0, 0, reply_name)
            if not self.__m_request or not self.__m_reply:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, ""
                )
            return ServiceResult.s_Ok(self.__m_name, "")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_CHANNEL_FAILED}: {exc}", StatusCode.ERROR, ""
            )
        finally:
            pass

    def m_attach(self, name: str) -> ServiceResult[bool]:
        """Child: open the parent's memory and events."""
        try:
            self.__m_kernel = self.__m_load_kernel()
            self.__m_name = name
            if not self.__m_map(shared_memory.SharedMemory(name)):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, False
                )
            request_name = name + InferenceConstants.CHANNEL_REQUEST_SUFFIX
            reply_name = name + InferenceConstants.CHANNEL_REPLY_SUFFIX
            self.__m_request = self.__m_kernel.OpenEventW(self.EVENT_ACCESS, 0, request_name)
            self.__m_reply = self.__m_kernel.OpenEventW(self.EVENT_ACCESS, 0, reply_name)
            if not self.__m_request or not self.__m_reply:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, False
                )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_CHANNEL_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_set_status(self, status: int, delay_samples: int = 0) -> bool:
        """Publish the child's state (with its stream delay once ready)."""
        try:
            self.__m_words[self.WORD_DELAY] = delay_samples
            self.__m_words[self.WORD_CHILD_PID] = os.getpid()
            self.__m_words[self.WORD_STATUS] = status
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_status(self) -> int:
        """Return the child's state."""
        try:
            return int(self.__m_words[self.WORD_STATUS])
        except Exception:
            return self.STATUS_FAILED
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the child's stream delay."""
        try:
            return int(self.__m_words[self.WORD_DELAY])
        except Exception:
            return 0
        finally:
            pass

    def m_get_child_pid(self) -> int:
        """Return the child's own process id: a venv's python.exe only launches the real one."""
        try:
            return int(self.__m_words[self.WORD_CHILD_PID])
        except Exception:
            return 0
        finally:
            pass

    def m_request_reset(self) -> bool:
        """Parent: ask for a fresh stream now, so that the next hop does not wait for it."""
        try:
            self.__m_words[self.WORD_RESET] += 1
            self.__m_kernel.SetEvent(self.__m_request)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_reset(self, timeout_ms: float) -> bool:
        """Parent: wait until the requested fresh stream is ready; False when it takes longer."""
        try:
            deadline = time.perf_counter() + timeout_ms / 1000.0
            while int(self.__m_words[self.WORD_RESET_DONE]) != int(self.__m_words[self.WORD_RESET]):
                left = deadline - time.perf_counter()
                if left <= 0.0 or self.m_get_status() != self.STATUS_READY:
                    return False
                self.__m_kernel.WaitForSingleObject(self.__m_reply, math.ceil(left * 1000))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_exchange(self, hop_in: np.ndarray, hop_out: np.ndarray, timeout_ms: float) -> bool:
        """Parent: send one hop and wait for its reply; False when late or failed."""
        try:
            if self.m_get_status() != self.STATUS_READY:
                return False
            sequence = int(self.__m_words[self.WORD_REQUEST]) + 1
            self.__m_input[:] = hop_in
            self.__m_words[self.WORD_REQUEST] = sequence
            self.__m_kernel.SetEvent(self.__m_request)
            deadline = time.perf_counter() + timeout_ms / 1000.0
            while True:
                left = max(0.0, deadline - time.perf_counter())
                state = self.__m_kernel.WaitForSingleObject(self.__m_reply, math.ceil(left * 1000))
                if int(self.__m_words[self.WORD_REPLY]) == sequence:
                    hop_out[:] = self.__m_output
                    return True
                if state != self.WAIT_SIGNALLED and time.perf_counter() >= deadline:
                    return False
        except Exception:
            return False
        finally:
            pass

    def m_serve(self, handler: IHopHandler, parent_pid: int) -> bool:
        """Child: answer hops until the end; True when the parent said stop or exited."""
        parent = ProcessHandle(parent_pid, ProcessHandle.ACCESS_SYNCHRONIZE)
        try:
            if parent.m_get_value() is None:
                return False
            handles = (ctypes.c_void_p * 2)(self.__m_request, parent.m_get_value())
            seen_reset = int(self.__m_words[self.WORD_RESET])
            answered = int(self.__m_words[self.WORD_REPLY])
            incoming = np.zeros(self.__m_hop, np.float32)
            outgoing = np.zeros(self.__m_hop, np.float32)
            while True:
                woke = self.__m_kernel.WaitForMultipleObjects(2, handles, 0, self.INFINITE)
                if self.m_get_status() == self.STATUS_STOP:
                    return True
                if woke != self.WAIT_SIGNALLED:
                    return woke == self.WAIT_PARENT_EXITED
                sequence = int(self.__m_words[self.WORD_REQUEST])
                incoming[:] = self.__m_input
                if int(self.__m_words[self.WORD_RESET]) != seen_reset:
                    seen_reset = int(self.__m_words[self.WORD_RESET])
                    handler.m_reset()
                    self.__m_words[self.WORD_RESET_DONE] = seen_reset
                    self.__m_kernel.SetEvent(self.__m_reply)
                if sequence == answered:
                    continue  # woken for the reset only
                if not handler.m_handle(incoming, outgoing):
                    self.m_set_status(self.STATUS_FAILED)
                    return False
                self.__m_output[:] = outgoing
                self.__m_words[self.WORD_REPLY] = sequence
                answered = sequence
                self.__m_kernel.SetEvent(self.__m_reply)
        except Exception:
            self.m_set_status(self.STATUS_FAILED)
            return False
        finally:
            parent.m_close()

    def m_request_stop(self) -> bool:
        """Parent: tell the child to exit."""
        try:
            self.__m_words[self.WORD_STATUS] = self.STATUS_STOP
            self.__m_kernel.SetEvent(self.__m_request)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handles and the memory (the owner unlinks it)."""
        try:
            for handle in (self.__m_request, self.__m_reply):
                if handle:
                    self.__m_kernel.CloseHandle(handle)
            self.__m_request = None
            self.__m_reply = None
            self.__m_words = np.full(self.HEADER_WORDS, self.STATUS_FAILED, np.int64)
            self.__m_input = np.zeros(self.__m_hop, np.float32)
            self.__m_output = np.zeros(self.__m_hop, np.float32)
            if self.__m_memory is not None:
                self.__m_memory.close()
                if self.__m_owner:
                    self.__m_memory.unlink()
                self.__m_memory = None
            return True
        except Exception:
            return False
        finally:
            pass
