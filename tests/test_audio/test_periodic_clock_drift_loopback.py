"""Consumer-pull ASRC LoopbackReferenceService with +200 ppm drift & AEC convergence tests."""

import math

import numpy as np

from src.audio import (
    LoopbackReferenceService,
    PacketTimingSnapshot,
    WasapiLoopbackConstants,
)
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import EchoCancellationNode
from tests.support.periodic_drift_mock_factory import PeriodicDriftMockFactory


class TestPeriodicClockDriftLoopbackAndAec:
    """Verifies consumer-pull ASRC LoopbackReferenceService with +200 ppm drift & ERLE."""

    def test_periodic_asrc_200ppm_drift_eliminates_slips_and_restores_aec_erle(self) -> None:
        """Verify 200 ppm clock drift triggers zero slips and >25 dB AEC cancellation."""
        try:
            rng = np.random.default_rng(42)
            sr = 48000
            ppm = 200.0
            rate_ratio = 1.0 + ppm * 1e-6
            dur_s = 12.0
            n_mic = int(dur_s * sr)
            n_spk = math.ceil(n_mic * rate_ratio) + 4096

            raw = rng.standard_normal(n_spk).astype(np.float64)
            fft = np.fft.rfft(raw)
            freqs = np.fft.rfftfreq(n_spk, d=1.0 / float(sr))
            fft[(freqs < 200.0) | (freqs > 4000.0)] = 0.0
            x_spk = (np.fft.irfft(fft, n=n_spk) * 0.25).astype(np.float32)

            ir_len = 960
            t_ir = np.arange(ir_len, dtype=np.float64) / float(sr)
            ir = np.zeros(ir_len, dtype=np.float64)
            ir[0] = 1.0
            ir += 0.25 * rng.standard_normal(ir_len) * np.exp(-t_ir / 0.010)
            ir = (ir / np.sqrt(np.sum(ir**2)) * 0.6).astype(np.float32)

            idx_f = np.arange(n_mic, dtype=np.float64) * rate_ratio
            spk_on_mic = np.interp(
                idx_f, np.arange(n_spk, dtype=np.float64), x_spk.astype(np.float64)
            ).astype(np.float32)
            ac_delay = 960
            mic_echo = np.zeros(n_mic, dtype=np.float32)
            conv = np.convolve(spk_on_mic, ir, mode="full")[:n_mic]
            mic_echo[ac_delay:] = conv[: n_mic - ac_delay]
            mic_sig = mic_echo + (rng.standard_normal(n_mic) * 0.001).astype(np.float32)

            factory = PeriodicDriftMockFactory(sample_rate=sr, period_frames=480)
            svc = LoopbackReferenceService(factory=factory, sample_rate=sr, block_size=256)
            assert svc.m_set_target_device("{mock-periodic}", enabled=True).m_is_ok()
            svc.m_stop_event.set()
            if svc.m_thread is not None:
                svc.m_thread.join(timeout=1.0)
                svc.m_thread = None

            aec = EchoCancellationNode()
            aec.m_apply_parameter_batch(
                {
                    "cancelSpeakerLoop": True,
                    "aecStrength": 75.0,
                    "tailMs": 128.0,
                    "delayMode": "auto",
                    "dereverbEnabled": False,
                    "divergenceGuard": True,
                },
                enabled=True,
                mode=NodeConfigMode.BASIC,
            )

            pkt_frames = 480
            true_pkt_period_s = float(pkt_frames) / (float(sr) * rate_ratio)
            cons_period_s = 256.0 / 44100.0
            pkt_idx = 0
            next_pkt_t = true_pkt_period_s
            next_wake = next_pkt_t + float(rng.uniform(-0.002, 0.002))
            t_cons = cons_period_s
            phase_44 = 0
            mic_pos = 0
            pkt_seq = 0
            in_pow_late = 0.0
            out_pow_late = 0.0
            ref_buf = np.zeros(512, dtype=np.float32)
            blk_len = 256

            while mic_pos + 280 < n_mic:
                while next_wake <= t_cons and (pkt_idx + 1) * pkt_frames <= n_spk:
                    chunk = x_spk[pkt_idx * pkt_frames : (pkt_idx + 1) * pkt_frames]
                    svc.m_ring.m_write(chunk)
                    pkt_seq += 1
                    svc.m_pkt_seq = pkt_seq
                    qpc_ts = next_pkt_t + float(rng.uniform(-1.5e-5, 1.5e-5))
                    svc.m_latest_pkt_snap = PacketTimingSnapshot(
                        m_sequence=pkt_seq, m_frames=pkt_seq * pkt_frames, m_timestamp_s=qpc_ts
                    )
                    pkt_idx += 1
                    next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                    next_wake = max(
                        next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.002, 0.002))
                    )

                num = 256 * 160 - phase_44
                blk_len = (num + 146) // 147
                phase_44 = (phase_44 + blk_len * 147) - 256 * 160
                m_blk = mic_sig[mic_pos : mic_pos + blk_len]
                mic_pos += blk_len

                ref_view = ref_buf[:blk_len]
                has_ref = svc.m_read_aligned_block(ref_view, blk_len, now_s=t_cons)
                aec.m_set_reference_buffer(ref_view, has_ref)
                y = aec.m_process(m_blk)

                if t_cons >= 7.0:
                    in_pow_late += float(np.sum(m_blk.astype(np.float64) ** 2))
                    out_pow_late += float(np.sum(y.astype(np.float64) ** 2))
                t_cons += cons_period_s

            diag = svc.m_get_diagnostics()
            status = svc.m_get_status_dict()
            true_erle_db = 10.0 * math.log10(in_pow_late / max(1e-12, out_pow_late))
            assert diag.m_primed is True
            assert diag.m_underrun_count == 0
            assert diag.m_hard_skip_count == 0
            assert abs(diag.m_drift_ppm - ppm) < 25.0
            assert WasapiLoopbackConstants.KEY_DRIFT_PPM in status
            assert WasapiLoopbackConstants.KEY_UNDERRUN_COUNT in status
            assert true_erle_db > 25.0, (
                f"Expected >25 dB ERLE with Step 1 ASRC, got {true_erle_db:.1f} dB"
            )

            svc.m_pkt_seq += 1
            svc.m_latest_pkt_snap = PacketTimingSnapshot(
                m_sequence=svc.m_pkt_seq,
                m_frames=svc.m_pkt_seq * pkt_frames,
                m_timestamp_s=t_cons + 0.01,
                m_break_count=1,
            )
            svc.m_ring.m_reset()
            assert (
                svc.m_read_aligned_block(ref_buf[:blk_len], blk_len, now_s=t_cons + 0.02) is False
            )
            diag_after = svc.m_get_diagnostics()
            assert diag_after.m_discontinuity_count == 1
            assert diag_after.m_underrun_count == 1
            assert diag_after.m_primed is False
            svc.m_stop()
        except Exception:
            raise
        finally:
            pass
