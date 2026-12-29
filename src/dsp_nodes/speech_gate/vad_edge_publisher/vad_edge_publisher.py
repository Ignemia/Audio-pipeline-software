"""Turns per-block hook decisions into edge events with PTT release alignment."""

import time

from src.dsp_core import VoiceActivityEvent, VoiceActivityReason, VoiceActivityState
from src.dsp_nodes.speech_gate.speech_gate_block_reading import SpeechGateBlockReading
from src.dsp_nodes.speech_gate.speech_gate_event_ring import SpeechGateEventRing


class VadEdgePublisher:
    """active:true is published at decision time (L ms of free pre-roll before the audio);
    active:false is held back by L + releaseMs so an external PTT key never cuts the tail.
    """

    def __init__(self, node_id: str) -> None:
        """Start inactive with broadcasting enabled (shadow clones disable it)."""
        try:
            self.__m_node_id: str = node_id
            self.__m_ring: SpeechGateEventRing = SpeechGateEventRing()
            self.__m_enabled: bool = True
            self.__m_published_active: bool = False
            self.__m_release_countdown: int = -1
            self.__m_seq: int = 0
            self.__m_last_probability: float = 0.0
            self.__m_last_state: VoiceActivityState = VoiceActivityState.SILENT
            self.__m_backend: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize VadEdgePublisher") from exc
        finally:
            pass

    def m_set_enabled(self, enabled: bool) -> bool:
        """Enable/disable publishing (disabled publishers never queue events)."""
        try:
            self.__m_enabled = enabled
            if not enabled:
                self.__m_ring.m_clear()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True when events are queued for the broadcaster."""
        try:
            return self.__m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_follow_block(self, reading: SpeechGateBlockReading) -> bool:
        """Press or release the key for one block; True while the block counts as speech.

        A bypassed or faulted gate and a detector that warms up never hold the key down.
        """
        try:
            if reading.m_is_faulted or not reading.m_is_enabled:  # fading out: the key stays up
                is_fault = reading.m_is_faulted
                reason = VoiceActivityReason.FAULT if is_fault else VoiceActivityReason.BYPASS
                self.m_force_inactive(reason)
                return False
            is_active = reading.m_is_speech and reading.m_warmup_hops == 0
            self.m_update(
                is_active,
                reading.m_probability,
                reading.m_state,
                reading.m_sample_count,
                reading.m_release_hold_samples,
                reading.m_backend,
            )
            return is_active
        except Exception:
            return False
        finally:
            pass

    def m_update(
        self,
        active: bool,
        probability: float,
        state: VoiceActivityState,
        block_samples: int,
        release_hold_samples: int,
        backend: str,
    ) -> bool:
        """Advance one DSP block; queue at most the edges that became due."""
        try:
            self.__m_last_probability = probability
            self.__m_last_state = state
            self.__m_backend = backend
            if active:
                self.__m_release_countdown = -1
                if not self.__m_published_active:
                    return self.__m_emit(True, VoiceActivityReason.DECISION)
                return True
            if not self.__m_published_active:
                return True
            if self.__m_release_countdown < 0:
                self.__m_release_countdown = max(0, release_hold_samples)
            self.__m_release_countdown -= block_samples
            if self.__m_release_countdown <= 0:
                self.__m_release_countdown = -1
                return self.__m_emit(False, VoiceActivityReason.DECISION)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_force_inactive(self, reason: VoiceActivityReason) -> bool:
        """Publish active:false at once if active (bypass, fault, stop) and report silence.

        The last decision no longer holds, so state and probability must not say ACTIVE (KD-052).
        """
        try:
            self.__m_release_countdown = -1
            self.__m_last_state = VoiceActivityState.SILENT
            self.__m_last_probability = 0.0
            if not self.__m_published_active:
                return True
            return self.__m_emit(False, reason)
        except Exception:
            return False
        finally:
            pass

    def __m_emit(self, active: bool, reason: VoiceActivityReason) -> bool:
        """Record the edge and queue it when broadcasting is enabled."""
        try:
            self.__m_published_active = active
            self.__m_seq += 1
            if not self.__m_enabled:
                return True
            return self.__m_ring.m_push(self.m_make_event(reason))
        except Exception:
            return False
        finally:
            pass

    def m_make_event(self, reason: VoiceActivityReason) -> VoiceActivityEvent:
        """Build an event for the currently published state."""
        try:
            return VoiceActivityEvent(
                active=self.__m_published_active,
                probability=self.__m_last_probability,
                seq=self.__m_seq,
                state=self.__m_last_state,
                reason=reason,
                backend=self.__m_backend,
                timestamp_ns=time.time_ns(),
                node_id=self.__m_node_id,
            )
        except Exception:
            return VoiceActivityEvent(active=False, probability=0.0, seq=self.__m_seq)
        finally:
            pass

    def m_consume(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Broadcaster thread: pop queued edges."""
        try:
            if not self.__m_enabled:
                return 0
            return self.__m_ring.m_pop_into(out, max_n)
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Release (if active) and clear pending countdowns."""
        try:
            self.m_force_inactive(VoiceActivityReason.STOP)
            return True
        except Exception:
            return False
        finally:
            pass
