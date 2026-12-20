"""Task 10-002 (KD-021): BypassCrossfader states, fade shape, warm-up and allocation."""

import tracemalloc

import numpy as np
import pytest

from src.dsp_core import BypassAction
from src.dsp_math import BypassCrossfader
from tests.support.bypass_test_constants import BypassTestConstants as B


class TestBypassCrossfader:
    """T-BYP-01..08."""

    @staticmethod
    def c_Run(
        fader: BypassCrossfader, enabled: bool, count: int, warmup: int = 0
    ) -> tuple[BypassAction, np.ndarray]:
        """Drive one block of constant dry / wet signals the way AudioNode.m_process does."""
        try:
            dry = np.full(count, B.DRY, dtype=np.float32)
            action = fader.m_begin_block(enabled)
            if action == BypassAction.PASSTHROUGH:
                return action, dry
            if action == BypassAction.RESUME:
                assert fader.m_start_warmup(warmup)
            wet = np.full(count, B.WET, dtype=np.float32)
            return action, fader.m_finish_block(dry, wet).copy()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Ramp(start: float, end: float, length: int) -> np.ndarray:
        """Return the expected equal-gain ramp from start (excluded) to end (included)."""
        try:
            w = np.arange(1, length + 1, dtype=np.float64) / length
            return start * (1.0 - w) + end * w
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("enabled", [True, False])
    def test_t_byp_01_first_block_adopts_state_without_blend(self, enabled: bool) -> None:
        """T-BYP-01: after construction, reset and configure the first block has no blend."""
        try:
            fader = BypassCrossfader(B.FS)
            level = B.WET if enabled else B.DRY
            for prepare in (fader.m_reset, lambda: fader.m_configure(B.FS)):
                self.c_Run(fader, not enabled, B.BLOCK)
                assert prepare()
                _, out = self.c_Run(fader, enabled, B.BLOCK)
                if enabled:
                    np.testing.assert_array_equal(out, np.full(B.BLOCK, level, dtype=np.float32))
                else:
                    assert fader.m_begin_block(False) == BypassAction.PASSTHROUGH
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_02_switch_off_blends_to_dry_then_passes_through(self) -> None:
        """T-BYP-02: off gives one 960-sample linear ramp, then PASSTHROUGH."""
        try:
            fader = BypassCrossfader(B.FS)
            assert self.c_Run(fader, True, B.BLOCK)[0] == BypassAction.PROCESS
            actions, parts = zip(
                *[self.c_Run(fader, False, B.BLOCK) for _ in range(3)], strict=True
            )
            assert actions == (
                BypassAction.PROCESS,
                BypassAction.PROCESS,
                BypassAction.PASSTHROUGH,
            )
            out = np.concatenate(parts)
            ramp = self.c_Ramp(B.WET, B.DRY, B.FADE_48K)
            np.testing.assert_allclose(out[: B.FADE_48K], ramp, atol=B.LEVEL_TOL)
            np.testing.assert_array_equal(out[B.FADE_48K :], B.DRY)
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_03_switch_on_resumes_warms_up_then_blends(self) -> None:
        """T-BYP-03: on gives RESUME once, dry for whole warm-up blocks, then the ramp."""
        try:
            fader = BypassCrossfader(B.FS)
            assert self.c_Run(fader, False, B.BLOCK)[0] == BypassAction.PASSTHROUGH
            runs = [self.c_Run(fader, True, B.BLOCK, B.WARMUP) for _ in range(5)]
            assert [a for a, _ in runs] == [BypassAction.RESUME] + [BypassAction.PROCESS] * 4
            out = np.concatenate([y for _, y in runs])
            held = -(-B.WARMUP // B.BLOCK) * B.BLOCK
            np.testing.assert_array_equal(out[:held], B.DRY)
            ramp = self.c_Ramp(B.DRY, B.WET, B.FADE_48K)
            np.testing.assert_allclose(out[held : held + B.FADE_48K], ramp, atol=B.LEVEL_TOL)
            np.testing.assert_array_equal(out[held + B.FADE_48K :], B.WET)
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_04_toggle_during_blend_finishes_then_reverses(self) -> None:
        """T-BYP-04: off then on inside one fade ramps down fully, then up, without RESUME."""
        try:
            fader = BypassCrossfader(B.FS)
            self.c_Run(fader, True, B.BLOCK)
            runs = [self.c_Run(fader, i > 0, B.BLOCK) for i in range(6)]
            assert all(a == BypassAction.PROCESS for a, _ in runs)
            out = np.concatenate([y for _, y in runs])
            assert abs(float(np.min(out)) - B.DRY) < B.LEVEL_TOL
            assert float(out[-1]) == B.WET
            step = (B.WET - B.DRY) / B.FADE_48K
            assert float(np.max(np.abs(np.diff(out)))) <= step + B.LEVEL_TOL
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_05_switch_off_during_warmup_passes_through_at_once(self) -> None:
        """T-BYP-05: off during warm-up stops at once (dry was playing); next on is RESUME."""
        try:
            fader = BypassCrossfader(B.FS)
            self.c_Run(fader, False, B.BLOCK)
            assert self.c_Run(fader, True, B.BLOCK, B.FS)[0] == BypassAction.RESUME
            assert self.c_Run(fader, False, B.BLOCK)[0] == BypassAction.PASSTHROUGH
            assert self.c_Run(fader, True, B.BLOCK)[0] == BypassAction.RESUME
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_06_blend_never_exceeds_the_louder_signal(self) -> None:
        """T-BYP-06: for unrelated signals every output sample lies between dry and wet."""
        try:
            fader = BypassCrossfader(B.FS)
            rng = np.random.default_rng(6)
            for i in range(16):
                dry = rng.standard_normal(B.BLOCK).astype(np.float32)
                wet = rng.standard_normal(B.BLOCK).astype(np.float32)
                action = fader.m_begin_block(i % 4 < 2)
                if action == BypassAction.PASSTHROUGH:
                    continue
                if action == BypassAction.RESUME:
                    fader.m_start_warmup(0)
                out = fader.m_finish_block(dry, wet)
                assert np.all(out <= np.maximum(dry, wet) + B.LEVEL_TOL)
                assert np.all(out >= np.minimum(dry, wet) - B.LEVEL_TOL)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("fs", B.FS_LIST)
    def test_t_byp_07_sample_rate_sets_fade_length(self, fs: int) -> None:
        """T-BYP-07: the fade lasts 20 ms at every rate, also after m_configure."""
        try:
            fader = BypassCrossfader(B.FS)
            assert fader.m_configure(fs)
            self.c_Run(fader, True, 1)
            out = self.c_Run(fader, False, fs)[1]
            length = round(BypassCrossfader.FADE_MS * fs / 1000.0)
            assert int(np.sum(out > B.DRY + B.LEVEL_TOL)) == length - 1
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_08_no_allocation_while_switching(self) -> None:
        """T-BYP-08: 1000 blocks with constant switching retain under 8 KiB."""
        try:
            fader = BypassCrossfader(B.FS)
            dry = np.zeros(B.BLOCK, dtype=np.float32)
            wet = np.ones(B.BLOCK, dtype=np.float32)

            def run(blocks: int) -> bool:
                """Switch every fifth block."""
                for i in range(blocks):
                    action = fader.m_begin_block((i // 5) % 2 == 0)
                    if action == BypassAction.RESUME:
                        fader.m_start_warmup(B.WARMUP)
                    if action != BypassAction.PASSTHROUGH:
                        fader.m_finish_block(dry, wet)
                return True

            run(20)
            tracemalloc.start()
            before = tracemalloc.take_snapshot()
            run(B.ALLOC_BLOCKS)
            after = tracemalloc.take_snapshot()
            grown = sum(
                d.size_diff for d in after.compare_to(before, "filename") if d.size_diff > 0
            )
            assert grown < B.ALLOC_LIMIT_BYTES, grown
        except Exception:
            raise
        finally:
            tracemalloc.stop()

    def test_forced_resume_after_a_gap_behaves_like_a_bypass(self) -> None:
        """KD-024: a node that ran, then sat out of the chain, resumes with RESUME and a blend."""
        try:
            fader = BypassCrossfader(B.FS)
            self.c_Run(fader, True, B.BLOCK)
            assert fader.m_force_resume()
            action, out = self.c_Run(fader, True, B.BLOCK, warmup=0)
            assert action == BypassAction.RESUME
            np.testing.assert_allclose(
                out, self.c_Ramp(B.DRY, B.WET, B.FADE_48K)[: B.BLOCK], rtol=1e-5
            )
            assert self.c_Run(fader, True, B.BLOCK)[0] == BypassAction.PROCESS
            assert fader.m_force_resume()
            assert self.c_Run(fader, False, B.BLOCK)[0] == BypassAction.PASSTHROUGH
        except Exception:
            raise
        finally:
            pass

    def test_forced_resume_before_the_first_block_changes_nothing(self) -> None:
        """A node that never ran has clean memory: no warm-up, no blend at start-up."""
        try:
            fader = BypassCrossfader(B.FS)
            assert fader.m_force_resume()
            action, out = self.c_Run(fader, True, B.BLOCK)
            assert action == BypassAction.PROCESS
            assert float(np.max(np.abs(out - B.WET))) < B.LEVEL_TOL
        except Exception:
            raise
        finally:
            pass
