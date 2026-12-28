"""One-hop request and reply between two processes: shared memory plus two named events.

Windows only (the Inworld engine it serves is Windows with an NVIDIA card). The parent creates the
channel; the child attaches by name, answers one hop at a time and exits when the parent dies.
"""

import math
import os
import sys
import time
import uuid
from multiprocessing import shared_memory

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_inference.enums import HopChannelStatus, HopChannelWord
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import NamedEvent, ProcessHandle


class SharedHopChannel:
    """Header words, then the input hop, then the output hop."""

    HEADER_BYTES: int = len(HopChannelWord) * np.dtype(np.int64).itemsize
    SAMPLE_BYTES: int = np.dtype(np.float32).itemsize
    WAIT_PARENT_EXITED: int = 1  # the second handle the child waits on

    def __init__(self, hop_size: int = InferenceConstants.HOP_SAMPLES) -> None:
        """Start unopened."""
        try:
            self.__m_hop: int = hop_size
            self.__m_name: str = ""
            self.__m_memory: shared_memory.SharedMemory | None = None
            self.__m_owner: bool = False
            self.__m_words: np.ndarray = np.zeros(len(HopChannelWord), np.int64)
            self.__m_input: np.ndarray = np.zeros(hop_size, np.float32)
            self.__m_output: np.ndarray = np.zeros(hop_size, np.float32)
            self.__m_request: NamedEvent = NamedEvent()
            self.__m_reply: NamedEvent = NamedEvent()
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

    def __m_map(self, memory: shared_memory.SharedMemory) -> bool:
        """Point the views at the shared block."""
        try:
            header = self.HEADER_BYTES
            size = self.__m_hop * self.SAMPLE_BYTES
            self.__m_memory = memory
            self.__m_words = np.ndarray(len(HopChannelWord), np.int64, memory.buf, 0)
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
            self.__m_request = NamedEvent(request_name, create=True)
            self.__m_reply = NamedEvent(reply_name, create=True)
            if not (self.__m_request.m_is_open() and self.__m_reply.m_is_open()):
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
            self.__m_name = name
            if not self.__m_map(shared_memory.SharedMemory(name)):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, False
                )
            request_name = name + InferenceConstants.CHANNEL_REQUEST_SUFFIX
            reply_name = name + InferenceConstants.CHANNEL_REPLY_SUFFIX
            self.__m_request = NamedEvent(request_name)
            self.__m_reply = NamedEvent(reply_name)
            if not (self.__m_request.m_is_open() and self.__m_reply.m_is_open()):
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

    def m_set_status(self, status: HopChannelStatus, delay_samples: int = 0) -> bool:
        """Publish the child's state (with its stream delay once ready)."""
        try:
            self.__m_words[HopChannelWord.DELAY] = delay_samples
            self.__m_words[HopChannelWord.CHILD_PID] = os.getpid()
            self.__m_words[HopChannelWord.STATUS] = status
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_status(self) -> HopChannelStatus:
        """Return the child's state."""
        try:
            return HopChannelStatus(int(self.__m_words[HopChannelWord.STATUS]))
        except Exception:
            return HopChannelStatus.FAILED
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the child's stream delay."""
        try:
            return int(self.__m_words[HopChannelWord.DELAY])
        except Exception:
            return 0
        finally:
            pass

    def m_get_child_pid(self) -> int:
        """Return the child's own process id: a venv's python.exe only launches the real one."""
        try:
            return int(self.__m_words[HopChannelWord.CHILD_PID])
        except Exception:
            return 0
        finally:
            pass

    def m_request_reset(self) -> bool:
        """Parent: ask for a fresh stream now, so that the next hop does not wait for it."""
        try:
            self.__m_words[HopChannelWord.RESET] += 1
            return self.__m_request.m_set()
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_reset(self, timeout_ms: float) -> bool:
        """Parent: wait until the requested fresh stream is ready; False when it takes longer."""
        try:
            deadline = time.perf_counter() + timeout_ms / DspBaseConstants.MS_PER_SEC
            done, asked = HopChannelWord.RESET_DONE, HopChannelWord.RESET
            while int(self.__m_words[done]) != int(self.__m_words[asked]):
                left = deadline - time.perf_counter()
                if left <= 0.0 or self.m_get_status() != HopChannelStatus.READY:
                    return False
                self.__m_reply.m_wait(math.ceil(left * DspBaseConstants.MS_PER_SEC))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_exchange(self, hop_in: np.ndarray, hop_out: np.ndarray, timeout_ms: float) -> bool:
        """Parent: send one hop and wait for its reply; False when late or failed."""
        try:
            if self.m_get_status() != HopChannelStatus.READY:
                return False
            sequence = int(self.__m_words[HopChannelWord.REQUEST]) + 1
            self.__m_input[:] = hop_in
            self.__m_words[HopChannelWord.REQUEST] = sequence
            self.__m_request.m_set()
            deadline = time.perf_counter() + timeout_ms / DspBaseConstants.MS_PER_SEC
            while True:
                left = max(0.0, deadline - time.perf_counter())
                state = self.__m_reply.m_wait(math.ceil(left * DspBaseConstants.MS_PER_SEC))
                if int(self.__m_words[HopChannelWord.REPLY]) == sequence:
                    hop_out[:] = self.__m_output
                    return True
                if state != NamedEvent.WAIT_SIGNALLED and time.perf_counter() >= deadline:
                    return False
        except Exception:
            return False
        finally:
            pass

    def m_serve(self, handler: IHopHandler, parent: ProcessHandle) -> bool:
        """Child: answer hops until the end; True when the parent said stop or exited.

        parent is the caller's handle to the app, opened before anything that takes long, so
        that Windows cannot give the app's id to another program in between.
        """
        try:
            parent_handle = parent.m_get_value()
            if parent_handle is None:
                return False
            seen_reset = int(self.__m_words[HopChannelWord.RESET])
            answered = int(self.__m_words[HopChannelWord.REPLY])
            incoming = np.zeros(self.__m_hop, np.float32)
            outgoing = np.zeros(self.__m_hop, np.float32)
            while True:
                woke = self.__m_request.m_wait_or(parent_handle)
                if self.m_get_status() == HopChannelStatus.STOP:
                    return True
                if woke != NamedEvent.WAIT_SIGNALLED:
                    return woke == self.WAIT_PARENT_EXITED
                sequence = int(self.__m_words[HopChannelWord.REQUEST])
                incoming[:] = self.__m_input
                if int(self.__m_words[HopChannelWord.RESET]) != seen_reset:
                    seen_reset = int(self.__m_words[HopChannelWord.RESET])
                    handler.m_reset()
                    self.__m_words[HopChannelWord.RESET_DONE] = seen_reset
                    self.__m_reply.m_set()
                if sequence == answered:
                    continue  # woken for the reset only
                if not handler.m_handle(incoming, outgoing):
                    self.m_set_status(HopChannelStatus.FAILED)
                    return False
                self.__m_output[:] = outgoing
                self.__m_words[HopChannelWord.REPLY] = sequence
                answered = sequence
                self.__m_reply.m_set()
        except Exception:
            self.m_set_status(HopChannelStatus.FAILED)
            return False
        finally:
            pass

    def m_request_stop(self) -> bool:
        """Parent: tell the child to exit."""
        try:
            self.__m_words[HopChannelWord.STATUS] = HopChannelStatus.STOP
            return self.__m_request.m_set()
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handles and the memory (the owner unlinks it)."""
        try:
            self.__m_request.m_close()
            self.__m_reply.m_close()
            self.__m_words = np.full(len(HopChannelWord), HopChannelStatus.FAILED, np.int64)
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
