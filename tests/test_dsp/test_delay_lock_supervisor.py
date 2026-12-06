"""Unit tests for M11.2 Step 2 DelayLockSupervisor hop budgets, escalation, cooldown & speech
immunity.
"""

from src.dsp_nodes.aec import AecConstants
from src.dsp_nodes.aec.delay_lock_supervisor import DelayLockSupervisor


class TestDelayLockSupervisor:
    """Verifies two-tier escalation, rate invariance, silence/excitation gating, and false-unlock
    immunity.
    """

    def test_sample_rate_hop_invariance_and_reset(self) -> None:
        sup_48 = DelayLockSupervisor(sample_rate=48000)
        sup_96 = DelayLockSupervisor(sample_rate=96000)
        sup_16 = DelayLockSupervisor(sample_rate=16000)

        # At 2x sample rate, twice as many 128-sample hops are required before Tier-1 probing starts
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

    def test_two_tier_erle_and_divergence_escalation_with_cooldown(self) -> None:
        sup = DelayLockSupervisor(sample_rate=48000)
        assert sup.m_on_lock_acquired(divergence_resets=2) is True

        # Divergence +1 below anchor with low ERLE triggers Tier-1 DTD probe immediately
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

        # Divergence +2 triggers Tier-2 unlock and arms 512 ms cooldown (~192 hops)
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

        # Re-lock immediately; another divergence surge inside cooldown must NOT thrash-unlock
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

        # Wait out remaining cooldown -> unlocks cleanly once cooldown expires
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

    def test_silence_freeze_healthy_decay_and_in_tail_immunity(self) -> None:
        sup = DelayLockSupervisor(sample_rate=48000)
        # Accumulate 100 poor-ERLE blocks (< 112 probe threshold)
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

        # Silence / low-ref blocks must NOT push counters toward unlock
        for _ in range(400):
            _, trig_s = sup.m_observe(
                is_locked=True,
                has_ref=False,
                ref_energy=DspRef.LOW_ENERGY,
                erle_db=0.0,
                divergence_resets=0,
            )
            assert trig_s is False

        # Healthy ERLE (>= 5 dB) decays poor blocks at 4x rate -> 26 healthy blocks clear 100 poor
        # blocks
        for _ in range(32):
            sup.m_observe(
                is_locked=True,
                has_ref=True,
                ref_energy=1e-2,
                erle_db=8.0,
                divergence_resets=5,
            )
        assert sup.m_is_degraded() is False

        # Confirming in-tail alignment during probing clears degraded state & re-anchors divergence
        sup.m_observe(
            is_locked=True, has_ref=True, ref_energy=1e-2, erle_db=1.0, divergence_resets=6
        )
        assert sup.m_is_degraded() is True
        assert sup.m_on_in_tail_confirmed(divergence_resets=6) is True
        assert sup.m_is_degraded() is False
        assert sup.m_get_unlock_count() == 0


class DspRef:
    """Reference energy constant helper avoiding inline literals in test."""

    LOW_ENERGY: float = AecConstants.CORR_MIN_REF_ENERGY * 0.1
