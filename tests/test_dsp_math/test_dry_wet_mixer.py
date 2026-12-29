"""DryWetMixer: fade-in, declick, mute policy, hold and dry ramp."""

import numpy as np

from src.dsp_math import DryWetMixer

HOLD = 4800  # LEVEL_HOLD_MS and LEVEL_RISE_MS
RISE = 4800
RATE = 48000
BLOCK = 256
FADE = 480  # DryWetMixer.FADE_MS at 48 kHz


class TestDryWetMixer:
    """The input is +0.5 and the processed signal -0.5, so every jump would be 1.0."""

    @staticmethod
    def c_Run(mixer: DryWetMixer, blocks: int, wet_valid: int = BLOCK) -> np.ndarray:
        """Mix constant blocks and return them joined."""
        try:
            dry = np.full(BLOCK, 0.5, dtype=np.float32)
            wet = np.full(BLOCK, -0.5, dtype=np.float32)
            out = np.zeros(BLOCK, dtype=np.float32)
            parts = []
            for _ in range(blocks):
                assert mixer.m_mix_into(dry, wet, wet_valid, out, BLOCK)
                parts.append(out.copy())
            return np.concatenate(parts)
        except Exception:
            raise
        finally:
            pass

    def test_processed_signal_fades_in_over_ten_milliseconds(self) -> None:
        """A linear blend from the input to the processed signal, then only the latter."""
        try:
            out = self.c_Run(DryWetMixer(RATE, BLOCK), 3)
            share = np.minimum(np.arange(1, 3 * BLOCK + 1) / FADE, 1.0)
            np.testing.assert_allclose(out, 0.5 - share, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_a_dropout_is_faded_out_without_a_jump(self) -> None:
        """When the processed signal is missing the step to the input decays over the fade."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            before = self.c_Run(mixer, 3)
            after = self.c_Run(mixer, 3, wet_valid=0)
            joined = np.concatenate([before, after])
            assert after[0] == before[-1]
            assert float(np.max(np.abs(np.diff(joined)))) <= 1.0 / FADE + 1e-6
            np.testing.assert_array_equal(after[FADE:], 0.5)
        except Exception:
            raise
        finally:
            pass

    def test_a_gap_goes_on_at_the_level_of_the_mix_and_then_rises(self) -> None:
        """KD-073: a late block between two words must not let the room noise through."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            dry = np.full(BLOCK, 0.5, dtype=np.float32)
            quiet = np.full(BLOCK, 0.005, dtype=np.float32)
            out = np.zeros(BLOCK, dtype=np.float32)
            blocks = []
            for index in range(20 + (HOLD + RISE) // BLOCK + 2):
                assert mixer.m_mix_into(dry, quiet, BLOCK if index < 20 else 0, out, BLOCK)
                blocks.append(out.copy())
            gap = np.concatenate(blocks[20:])
            np.testing.assert_allclose(gap[:HOLD], 0.005, rtol=0.02)
            np.testing.assert_allclose(gap[HOLD + RISE // 2], 0.25, rtol=0.02)
            np.testing.assert_array_equal(gap[HOLD + RISE :], 0.5)
            assert float(np.max(np.abs(np.diff(gap)))) <= 1.0 / RISE

            assert mixer.m_mix_into(dry, quiet, BLOCK, out, BLOCK) and mixer.m_reset()
            assert mixer.m_mix_into(dry, quiet, 0, out, BLOCK)
            np.testing.assert_array_equal(out, 0.5)  # nothing is known of a new stream
        except Exception:
            raise
        finally:
            pass

    def test_a_partly_missing_block_keeps_the_rest_continuous(self) -> None:
        """Only the first wet_valid samples are mixed; the rest joins them and ends dry."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            before = self.c_Run(mixer, 3)
            partial = self.c_Run(mixer, 1, wet_valid=100)
            rest = self.c_Run(mixer, 2, wet_valid=0)
            joined = np.concatenate([before, partial, rest])
            np.testing.assert_array_equal(partial[:100], -0.5)
            assert float(np.max(np.abs(np.diff(joined)))) <= 1.0 / FADE + 1e-6
            assert rest[-1] == 0.5
        except Exception:
            raise
        finally:
            pass

    def test_mute_policy_gives_silence_without_processed_signal(self) -> None:
        """With mute on, a dropout decays to zero instead of the input."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            assert mixer.m_set_mute(True)
            np.testing.assert_array_equal(self.c_Run(mixer, 2, wet_valid=0), 0.0)
            before = self.c_Run(mixer, 3)
            after = self.c_Run(mixer, 3, wet_valid=0)
            joined = np.concatenate([before, after])
            assert float(np.max(np.abs(np.diff(joined)))) <= 1.0 / FADE + 1e-6
            np.testing.assert_array_equal(after[FADE:], 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_hold_and_declick_request_start_at_the_last_sample(self) -> None:
        """The next block joins whatever played last."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            assert mixer.m_hold(0.9)
            assert self.c_Run(mixer, 1)[0] == np.float32(0.9)
            settled = self.c_Run(mixer, 3)
            assert settled[-1] == -0.5
            assert mixer.m_set_dry_gain(1.0, immediate=True) and mixer.m_request_declick()
            out = self.c_Run(mixer, 3)
            assert out[0] == -0.5 and out[-1] == 0.5
            assert float(np.max(np.abs(np.diff(out)))) <= 1.0 / FADE + 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_dry_gain_is_ramped_unless_immediate(self) -> None:
        """A new dry share glides; an immediate one applies from the first sample."""
        try:
            mixer = DryWetMixer(RATE, BLOCK)
            self.c_Run(mixer, 3)
            assert mixer.m_set_dry_gain(1.0)
            ramp = self.c_Run(mixer, 40)
            steps = np.diff(ramp)
            assert ramp[0] < -0.49 and abs(ramp[-1] - 0.5) < 1e-4
            assert float(np.min(steps)) >= 0.0 and float(np.max(steps)) < 2.0 / 960.0
            assert mixer.m_set_dry_gain(0.0, immediate=True)
            np.testing.assert_array_equal(self.c_Run(mixer, 1), -0.5)
        except Exception:
            raise
        finally:
            pass
