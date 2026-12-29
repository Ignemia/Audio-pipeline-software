"""The child's end of a hop channel: answers one hop at a time until the parent stops or dies."""

import os

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.enums import HopChannelStatus, HopChannelWord
from src.dsp_inference.hop_channel_memory import HopChannelMemory
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import NamedEvent, ProcessHandle


class HopChannelChild:
    """Attaches to the parent's channel by name, publishes its state and serves the hops."""

    WAIT_PARENT_EXITED: int = 1  # the second handle the child waits on

    def __init__(self, hop_size: int = InferenceConstants.HOP_SAMPLES) -> None:
        """Start unopened."""
        try:
            self.__m_hop: int = hop_size
            self.__m_memory: HopChannelMemory = HopChannelMemory(hop_size)
            self.__m_request: NamedEvent = NamedEvent()
            self.__m_reply: NamedEvent = NamedEvent()
        except Exception as exc:
            raise RuntimeError("Failed to initialize HopChannelChild") from exc
        finally:
            pass

    def m_attach(self, name: str) -> ServiceResult[bool]:
        """Open the parent's memory and events."""
        try:
            if not self.__m_memory.m_attach(name):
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
            self.__m_memory.m_words[HopChannelWord.DELAY] = delay_samples
            self.__m_memory.m_words[HopChannelWord.CHILD_PID] = os.getpid()
            self.__m_memory.m_words[HopChannelWord.STATUS] = status
            return True
        except Exception:
            return False
        finally:
            pass

    def m_serve(self, handler: IHopHandler, parent: ProcessHandle) -> bool:
        """Answer hops until the end; True when the parent said stop or exited.

        A hop or a fresh stream that fails ends it with the status FAILED.

        parent is the caller's handle to the app, opened before anything that takes long, so
        that Windows cannot give the app's id to another program in between.
        """
        try:
            parent_handle = parent.m_get_value()
            if parent_handle is None:
                return False
            seen_reset = int(self.__m_memory.m_words[HopChannelWord.RESET])
            answered = int(self.__m_memory.m_words[HopChannelWord.REPLY])
            incoming = np.zeros(self.__m_hop, np.float32)
            outgoing = np.zeros(self.__m_hop, np.float32)
            while True:
                woke = self.__m_request.m_wait_or(parent_handle)
                if self.__m_memory.m_get_status() == HopChannelStatus.STOP:
                    return True
                if woke != NamedEvent.WAIT_SIGNALLED:
                    return woke == self.WAIT_PARENT_EXITED
                sequence = int(self.__m_memory.m_words[HopChannelWord.REQUEST])
                incoming[:] = self.__m_memory.m_input
                if int(self.__m_memory.m_words[HopChannelWord.RESET]) != seen_reset:
                    seen_reset = int(self.__m_memory.m_words[HopChannelWord.RESET])
                    if not handler.m_reset():  # the old sound is still in it: start again
                        self.m_set_status(HopChannelStatus.FAILED)
                        self.__m_reply.m_set()  # the parent waits for the reset
                        return False
                    self.__m_memory.m_words[HopChannelWord.RESET_DONE] = seen_reset
                    self.__m_reply.m_set()
                if sequence == answered:
                    continue  # woken for the reset only
                if not handler.m_handle(incoming, outgoing):
                    self.m_set_status(HopChannelStatus.FAILED)
                    return False
                self.__m_memory.m_output[:] = outgoing
                self.__m_memory.m_words[HopChannelWord.REPLY] = sequence
                answered = sequence
                self.__m_reply.m_set()
        except Exception:
            self.m_set_status(HopChannelStatus.FAILED)
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Release the handles and the memory."""
        try:
            self.__m_request.m_close()
            self.__m_reply.m_close()
            return self.__m_memory.m_close()
        except Exception:
            return False
        finally:
            pass
