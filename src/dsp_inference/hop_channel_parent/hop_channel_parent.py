"""The app's end of a hop channel: shared memory plus two named events.

Windows only (the Inworld engine it serves is Windows with an NVIDIA card). The parent creates the
channel; the child attaches by name, answers one hop at a time and exits when the parent dies.
"""

import math
import sys
import time
import uuid

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_inference.enums import HopChannelStatus, HopChannelWord
from src.dsp_inference.hop_channel_memory import HopChannelMemory
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import NamedEvent


class HopChannelParent:
    """Creates the channel, sends hops and waits for the replies, never longer than asked."""

    def __init__(self, hop_size: int = InferenceConstants.HOP_SAMPLES) -> None:
        """Start unopened."""
        try:
            self.__m_memory: HopChannelMemory = HopChannelMemory(hop_size)
            self.__m_request: NamedEvent = NamedEvent()
            self.__m_reply: NamedEvent = NamedEvent()
        except Exception as exc:
            raise RuntimeError("Failed to initialize HopChannelParent") from exc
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

    def m_create(self) -> ServiceResult[str]:
        """Create the memory and events; data is the channel name."""
        try:
            if not HopChannelParent.s_IsSupported():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_UNSUPPORTED, StatusCode.ERROR, ""
                )
            name = f"{InferenceConstants.CHANNEL_NAME_PREFIX}{uuid.uuid4().hex}"
            if not self.__m_memory.m_create(name):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, ""
                )
            request_name = name + InferenceConstants.CHANNEL_REQUEST_SUFFIX
            reply_name = name + InferenceConstants.CHANNEL_REPLY_SUFFIX
            self.__m_request = NamedEvent(request_name, create=True)
            self.__m_reply = NamedEvent(reply_name, create=True)
            if not (self.__m_request.m_is_open() and self.__m_reply.m_is_open()):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_CHANNEL_FAILED, StatusCode.ERROR, ""
                )
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_CHANNEL_FAILED}: {exc}", StatusCode.ERROR, ""
            )
        finally:
            pass

    def m_get_status(self) -> HopChannelStatus:
        """Return the child's state."""
        try:
            return self.__m_memory.m_get_status()
        except Exception:
            return HopChannelStatus.FAILED
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the child's stream delay."""
        try:
            return int(self.__m_memory.m_words[HopChannelWord.DELAY])
        except Exception:
            return 0
        finally:
            pass

    def m_get_child_pid(self) -> int:
        """Return the child's own process id: a venv's python.exe only launches the real one."""
        try:
            return int(self.__m_memory.m_words[HopChannelWord.CHILD_PID])
        except Exception:
            return 0
        finally:
            pass

    def m_request_reset(self) -> bool:
        """Ask for a fresh stream now, so that the next hop does not wait for it."""
        try:
            self.__m_memory.m_words[HopChannelWord.RESET] += 1
            return self.__m_request.m_set()
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_reset(self, timeout_ms: float) -> bool:
        """Wait until the requested fresh stream is ready; False when it takes longer."""
        try:
            deadline = time.perf_counter() + timeout_ms / TimeUnitConstants.MS_PER_SEC
            done, asked = HopChannelWord.RESET_DONE, HopChannelWord.RESET
            while int(self.__m_memory.m_words[done]) != int(self.__m_memory.m_words[asked]):
                left = deadline - time.perf_counter()
                if left <= 0.0 or self.m_get_status() != HopChannelStatus.READY:
                    return False
                self.__m_reply.m_wait(math.ceil(left * TimeUnitConstants.MS_PER_SEC))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_exchange(self, hop_in: np.ndarray, hop_out: np.ndarray, timeout_ms: float) -> bool:
        """Send one hop and wait for its reply; False when late or failed."""
        try:
            if self.m_get_status() != HopChannelStatus.READY:
                return False
            sequence = int(self.__m_memory.m_words[HopChannelWord.REQUEST]) + 1
            self.__m_memory.m_input[:] = hop_in
            self.__m_memory.m_words[HopChannelWord.REQUEST] = sequence
            self.__m_request.m_set()
            deadline = time.perf_counter() + timeout_ms / TimeUnitConstants.MS_PER_SEC
            while True:
                left = max(0.0, deadline - time.perf_counter())
                state = self.__m_reply.m_wait(math.ceil(left * TimeUnitConstants.MS_PER_SEC))
                if int(self.__m_memory.m_words[HopChannelWord.REPLY]) == sequence:
                    hop_out[:] = self.__m_memory.m_output
                    return True
                if state != NamedEvent.WAIT_SIGNALLED and time.perf_counter() >= deadline:
                    return False
        except Exception:
            return False
        finally:
            pass

    def m_request_stop(self) -> bool:
        """Tell the child to exit."""
        try:
            self.__m_memory.m_words[HopChannelWord.STATUS] = HopChannelStatus.STOP
            return self.__m_request.m_set()
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handles and the memory, which is unlinked."""
        try:
            self.__m_request.m_close()
            self.__m_reply.m_close()
            return self.__m_memory.m_close()
        except Exception:
            return False
        finally:
            pass
