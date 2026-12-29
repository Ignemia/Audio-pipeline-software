"""Audio side of the speech gate: lookahead delay, click-free fade and gated output."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, StepDeclicker
from src.dsp_nodes.speech_gate.enums import GateOutputMode
from src.dsp_nodes.speech_gate.gate_fade_envelope import GateFadeEnvelope
from src.dsp_nodes.speech_gate.gate_scratch_buffers import GateScratchBuffers
from src.dsp_nodes.speech_gate.speech_delay_line import SpeechDelayLine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class GateOutputStage:
    """Delays and gates blocks; it is told whether to open and knows nothing about speech."""

    def __init__(self) -> None:
        """Start closed, without a delay, in GATE mode."""
        try:
            capacity = SpeechGateConstants.INITIAL_SCRATCH_CAPACITY
            self.__m_delay: SpeechDelayLine = SpeechDelayLine(1)
            self.__m_fade: GateFadeEnvelope = GateFadeEnvelope(capacity)
            self.__m_scratch: GateScratchBuffers = GateScratchBuffers(capacity)
            self.__m_active_delay: int = 0
            self.__m_active_mode: GateOutputMode = GateOutputMode.GATE
            self.__m_pending_geometry: bool = False
            self.__m_silent: bool = False
            self.__m_last_gain: float = 0.0
            # The first sound after the delay was emptied: how far off it is, and its own fade.
            self.__m_arrival: GateFadeEnvelope = GateFadeEnvelope(capacity)
            self.__m_arrival.m_reset(True)
            self.__m_samples_to_arrival: int = 0
            self.__m_mute_tail: StepDeclicker = StepDeclicker()
            self.__m_tail_samples: int = 0
            self.__m_tail_left: int = 0
            self.__m_last_output: float = 0.0
            self.__m_is_muted: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateOutputStage") from exc
        finally:
            pass

    def m_configure_delay(self, max_delay_samples: int) -> bool:
        """Control thread: rebuild the delay line for the longest lookahead."""
        try:
            return self.__m_delay.m_configure(max_delay_samples)
        except Exception:
            return False
        finally:
            pass

    def m_configure_fade(
        self, sample_rate: int, attack_ms: float, release_ms: float, floor_db: float
    ) -> bool:
        """Take over the ramp times and the gain of the closed gate."""
        try:
            silent_db = SpeechGateConstants.SILENT_FLOOR_DB
            arrival_ok = self.__m_arrival.m_configure(sample_rate, attack_ms, release_ms, silent_db)
            fade_ok = self.__m_fade.m_configure(sample_rate, attack_ms, release_ms, floor_db)
            return self.__m_configure_tail(sample_rate) and arrival_ok and fade_ok
        except Exception:
            return False
        finally:
            pass

    def __m_configure_tail(self, sample_rate: int) -> bool:
        """Set how long the last value decays, unless it is that long already."""
        try:
            tail = DspUnitConverter.s_MsToSamples(SpeechGateConstants.MUTE_TAIL_MS, sample_rate)
            if tail == self.__m_tail_samples:
                return True
            self.__m_tail_samples = tail
            self.__m_tail_left = 0
            return self.__m_mute_tail.m_configure(tail) and self.__m_mute_tail.m_ensure(tail)
        except Exception:
            return False
        finally:
            pass

    def m_request_geometry(self) -> bool:
        """Fade out first; m_is_geometry_due says when the new delay may be applied (KD-005)."""
        try:
            self.__m_pending_geometry = True
            return self.__m_fade.m_force_closed()
        except Exception:
            return False
        finally:
            pass

    def m_is_geometry_due(self) -> bool:
        """True when a requested change waits and the gain rests at the floor (KD-057)."""
        try:
            return self.__m_pending_geometry and self.__m_fade.m_is_closed()
        except Exception:
            return False
        finally:
            pass

    def m_apply_geometry(self, mode: GateOutputMode, delay_samples: int) -> bool:
        """Switch the delay tap and output mode (only while the gain rests at the floor)."""
        try:
            self.__m_active_mode = mode
            moved = self.__m_samples_to_arrival + delay_samples - self.__m_active_delay
            self.__m_samples_to_arrival = max(0, moved)
            self.__m_active_delay = delay_samples
            self.__m_pending_geometry = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_jump_to(self, is_open: bool) -> bool:
        """Set the gate fully open or closed without a ramp (fresh state only)."""
        try:
            return self.__m_fade.m_reset(is_open)
        except Exception:
            return False
        finally:
            pass

    def m_clear_delay(self) -> bool:
        """Forget the delayed sound."""
        try:
            self.__m_samples_to_arrival = 0
            self.__m_tail_left = 0
            self.__m_last_output = 0.0
            return self.__m_arrival.m_reset(True) and self.__m_delay.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_fade_first_sound(self) -> bool:
        """The delay was emptied while sound runs: let its first sound rise over the attack.

        The gate can be open by then, and that sound begins in the middle of a wave.
        """
        try:
            self.__m_samples_to_arrival = self.__m_active_delay
            return self.__m_arrival.m_reset(False)
        except Exception:
            return False
        finally:
            pass

    def __m_shape_first_sound(self, delayed: np.ndarray, sample_count: int) -> bool:
        """Audio thread: apply that rise in place; True while there is something to do."""
        try:
            if self.__m_arrival.m_is_unity():
                return False
            start = min(sample_count, self.__m_samples_to_arrival)  # silence up to there
            self.__m_samples_to_arrival -= start
            if start < sample_count:
                rise = self.__m_scratch.m_get_gain(sample_count - start)
                self.__m_arrival.m_fill_gain(rise, sample_count - start, target_open=True)
                np.multiply(delayed[start:], rise, out=delayed[start:])
            return True
        except Exception as exc:
            raise RuntimeError("Fading the first sound in failed") from exc
        finally:
            pass

    def m_begin_block(self) -> bool:
        """Audio thread: the next block arrives; it is not stored yet."""
        try:
            return self.__m_delay.m_begin_block()
        except Exception:
            return False
        finally:
            pass

    def m_ensure(self, sample_count: int) -> bool:
        """Grow the working arrays when a block is larger than any before."""
        try:
            return self.__m_scratch.m_ensure(sample_count) and self.__m_fade.m_ensure_capacity(
                sample_count
            )
        except Exception:
            return False
        finally:
            pass

    def m_store_block(self, audio_buffer: np.ndarray) -> int:
        """Put one block into the delay line and read the delayed one."""
        try:
            delayed = self.__m_scratch.m_get_delayed(int(audio_buffer.shape[0]))
            return self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
        except Exception as exc:
            raise RuntimeError("Storing a block in the lookahead delay failed") from exc
        finally:
            pass

    def m_render(
        self, audio_buffer: np.ndarray, is_open: bool, floor_db: float, is_faulted: bool
    ) -> np.ndarray:
        """Move the gain toward is_open and return the gated block (0 alloc, 0 locks).

        A block of a faulted detector never counts as silent, even when the gate is closed.
        """
        try:
            sample_count = int(audio_buffer.shape[0])
            fade = self.__m_fade
            self.__m_is_muted = False
            self.__m_shape_first_sound(self.__m_scratch.m_get_delayed(sample_count), sample_count)
            gain = self.__m_scratch.m_get_gain(sample_count)
            out = self.__m_scratch.m_get_out(sample_count)
            was_unity, was_closed = fade.m_is_unity(), fade.m_is_closed()
            was_gliding = fade.m_is_floor_gliding()
            fade.m_fill_gain(gain, sample_count, is_open)
            is_gating = self.__m_active_mode == GateOutputMode.GATE
            held_closed = is_gating and was_closed and fade.m_is_closed() and not was_gliding
            is_floor_silent = floor_db <= SpeechGateConstants.SILENT_FLOOR_DB
            self.__m_silent = held_closed and is_floor_silent and not is_faulted
            if is_gating:
                np.multiply(self.__m_scratch.m_get_delayed(sample_count), gain, out=out)
            elif was_unity and fade.m_is_unity():  # no ramp inside this block
                np.copyto(out, audio_buffer)
            else:
                np.multiply(audio_buffer, gain, out=out)
            self.__m_last_gain = float(gain[sample_count - 1])
            return self.__m_finish_output(out)
        except Exception as exc:
            raise RuntimeError("Gating a block failed") from exc
        finally:
            pass

    def __m_finish_output(self, block: np.ndarray) -> np.ndarray:
        """Audio thread: add what is left of the decaying value; keep the last value played."""
        try:
            sample_count = int(block.shape[0])
            if self.__m_tail_left > 0:
                self.__m_mute_tail.m_apply(block, 0, sample_count)
                self.__m_tail_left -= sample_count
            last = float(block[sample_count - 1])
            self.__m_last_output = last if math.isfinite(last) else 0.0
            return block
        except Exception as exc:
            raise RuntimeError("Finishing the output of the gate failed") from exc
        finally:
            pass

    def __m_mute(self) -> bool:
        """Audio thread: go on from gain 0; the first silent block starts the decay."""
        try:
            if not self.__m_is_muted:
                self.__m_is_muted = True
                self.__m_tail_left = self.__m_tail_samples
                self.__m_mute_tail.m_hold(self.__m_last_output)
            return self.__m_fade.m_mute()
        except Exception as exc:
            raise RuntimeError("Muting the gate failed") from exc
        finally:
            pass

    def m_recover_block(self, audio_buffer: np.ndarray, gain: float) -> np.ndarray:
        """Block the node could not process: the delayed sound, or silence when gain is 0.

        A gate that was not open opens with its attack; the next good block goes on from the
        gain that was reached. A gate that fails closed lets no sound out at once: only the last
        value played before decays over MUTE_TAIL_MS, so that the silence begins without a click.
        """
        try:
            self.__m_silent = False
            sample_count = int(audio_buffer.shape[0])
            fits = sample_count <= self.__m_scratch.m_get_capacity()
            if not fits and gain > 0.0:
                return audio_buffer
            if not fits and not self.__m_scratch.m_ensure(sample_count):
                raise RuntimeError("no room for the silent block")
            delayed = self.__m_scratch.m_get_delayed(sample_count)
            self.__m_delay.m_recover_block(
                audio_buffer, delayed, self.__m_active_delay, gain == 0.0
            )
            if gain == 0.0:
                self.__m_mute()
            elif not self.__m_fade.m_is_unity():
                ramp = self.__m_scratch.m_get_gain(sample_count)
                self.__m_fade.m_fill_gain(ramp, sample_count, target_open=True)
                np.multiply(delayed, ramp, out=delayed)
            return self.__m_finish_output(delayed)
        except Exception:
            return audio_buffer if gain > 0.0 else np.zeros_like(audio_buffer)
        finally:
            pass

    def m_get_last_gain(self) -> float:
        """Return the gain at the end of the last rendered block."""
        try:
            return self.__m_last_gain
        except Exception:
            return 0.0
        finally:
            pass

    def m_is_silent(self) -> bool:
        """True when the last block was held closed throughout, and that level is silence."""
        try:
            return self.__m_silent
        except Exception:
            return False
        finally:
            pass
