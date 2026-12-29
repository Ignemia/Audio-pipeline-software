"""Unit tests for M11.2 Step 2 DelayLockSupervisor hop budgets and escalation."""

from src.dsp_nodes.aec.delay_lock_supervisor import DelayLockSupervisor
from tests.support.dsp_ref_constants import DspRefConstants


class TestDelayLockSupervisor:
    """Verifies two-tier escalation, rate invariance, silence gating, and speech immunity."""

    def test_sample_rate_hop_invariance_and_reset(self) -> None:
        """Verify hop budgets scale proportionally with sample rate and reset cleanly."""
        try:
            sup_48 = DelayLockSupervisor(sample_rate=48000)
            sup_96 = DelayLockSupervisor(sample_rate=96000)
            sup_16 = DelayLockSupervisor(sample_rate=16000)

            probe_48 = 0
            for hop in range(1, 200):
                allow_probe, unlock = sup_48.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=0.0,
                    divergence_resets=0,
                )
                assert unlock is False or hop > 250
                if allow_probe:
                    probe_48 = hop
                    break

            probe_96 = 0
            for hop in range(1, 300):
                allow_probe, _ = sup_96.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=0.0,
                    divergence_resets=0,
                )
                if allow_probe:
                    probe_96 = hop
                    break

            probe_16 = 0
            for hop in range(1, 100):
                allow_probe, _ = sup_16.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=0.0,
                    divergence_resets=0,
                )
                if allow_probe:
                    probe_16 = hop
                    break

            assert probe_48 == 112
            assert probe_96 == 225
            assert probe_16 == 38
            assert sup_48.m_reset() is True
            assert sup_48.m_is_degraded() is False
            assert sup_48.m_get_unlock_count() == 0
        except Exception:
            raise
        finally:
            pass

    def test_two_tier_erle_and_divergence_escalation_with_cooldown(self) -> None:
        """Verify Tier-1 probe, Tier-2 unlock escalation, and unlock cooldown enforcement."""
        try:
            sup = DelayLockSupervisor(sample_rate=48000)
            assert sup.m_on_lock_acquired(divergence_resets=2) is True

            allow_probe, trigger_unlock = sup.m_observe(
                is_locked=True,
                has_ref=True,
                ref_energy=1e-2,
                erle_db=3.0,
                divergence_resets=3,
            )
            assert allow_probe is True
            assert trigger_unlock is False
            assert sup.m_is_degraded() is True

            allow_probe_2, trigger_unlock_2 = sup.m_observe(
                is_locked=True,
                has_ref=True,
                ref_energy=1e-2,
                erle_db=3.0,
                divergence_resets=4,
            )
            assert allow_probe_2 is True
            assert trigger_unlock_2 is True
            assert sup.m_get_unlock_count() == 1

            assert sup.m_on_lock_acquired(divergence_resets=4) is True
            for _ in range(20):
                _, unlock_cd = sup.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=1.0,
                    divergence_resets=10,
                )
                assert unlock_cd is False

            unlocked_after_cd = False
            for _ in range(190):
                _, unlock_cd = sup.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=1.0,
                    divergence_resets=10,
                )
                if unlock_cd:
                    unlocked_after_cd = True
                    break
            assert unlocked_after_cd is True
            assert sup.m_get_unlock_count() == 2
        except Exception:
            raise
        finally:
            pass

    def test_silence_freeze_healthy_decay_and_in_tail_immunity(self) -> None:
        """Verify silence stops escalation, healthy ERLE decays rapidly, and in-tail resets."""
        try:
            sup = DelayLockSupervisor(sample_rate=48000)
            for _ in range(100):
                allow_p, trig_u = sup.m_observe(
                    is_locked=True,
                    has_ref=True,
                    ref_energy=1e-2,
                    erle_db=0.0,
                    divergence_resets=0,
                )
                assert allow_p is False
                assert trig_u is False

            for _ in range(400):
                _, trig_s = sup.m_observe(
                    is_locked=True,
                    has_ref=False,
                    ref_energy=DspRefConstants.LOW_ENERGY,
                    erle_db=0.0,
                    divergence_resets=0,
                )
                assert trig_s is False

            # Silence froze the count: 12 more bad blocks reach the probe at 112.
            for blocks in range(101, 113):
                allow_p, _ = sup.m_observe(True, True, 1e-2, 0.0, 0)
                assert allow_p is (blocks == 112)
            assert sup.m_is_degraded() is True

            for healthy in range(1, 33):
                sup.m_observe(True, True, 1e-2, 8.0, 5)
                assert sup.m_is_degraded() is (healthy < 32)

            # The healthy run also forgot the bad blocks: the next probe needs all 112 again.
            needed = 0
            while not sup.m_observe(True, True, 1e-2, 0.0, 5)[0] and needed < 500:
                needed += 1
            assert needed + 1 == 112

            for _ in range(32):
                sup.m_observe(True, True, 1e-2, 8.0, 5)
            assert sup.m_is_degraded() is False

            sup.m_observe(
                is_locked=True, has_ref=True, ref_energy=1e-2, erle_db=1.0, divergence_resets=6
            )
            assert sup.m_is_degraded() is True
            assert sup.m_on_in_tail_confirmed(divergence_resets=6) is True
            assert sup.m_is_degraded() is False
            assert sup.m_get_unlock_count() == 0
        except Exception:
            raise
        finally:
            pass
