"""Parts of the echo canceller that are switched off do no work and return without old sound."""

from dataclasses import replace

import numpy as np
import pytest

from src.dsp_nodes.aec import AecConstants, AecParamKeys, EchoCancellationNode
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.late_reverb_suppressor import LateReverbSuppressor
from src.dsp_nodes.aec.residual_echo_suppressor import ResidualEchoSuppressor
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker
from tests.test_dsp.utils import Aec_Make_Far_End_Signal, Dsp_Set_Node_Params

BLOCK = AecConstants.PBFDAF_BLOCK_SIZE
RATE = 48000


class TestAecIdleParts:
    """Noise tracking belongs to dereverb, echo spectra to the residual echo suppression."""

    @staticmethod
    def s_CountCalls(monkeypatch: pytest.MonkeyPatch, owner: type, method: str) -> list[str]:
        """Return a list that grows with every call of the method."""
        try:
            calls: list[str] = []
            original = getattr(owner, method)

            def counted(self: object, *args: object, **kwargs: object) -> object:
                """Note the call and run it."""
                calls.append(method)
                return original(self, *args, **kwargs)

            monkeypatch.setattr(owner, method, counted)
            return calls
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Play(node: EchoCancellationNode, hops: int) -> bool:
        """Send hops of speaker sound and its echo through the node."""
        try:
            sound = Aec_Make_Far_End_Signal(hops * BLOCK, seed=6)
            for start in range(0, sound.shape[0], BLOCK):
                block = sound[start : start + BLOCK]
                node.m_set_reference_buffer(block, has_signal=True)
                node.m_process(0.5 * block)
            return node.m_get_fault_state().m_get_total_failures() == 0
        except Exception:
            raise
        finally:
            pass

    def test_noise_is_tracked_only_for_dereverb(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Dereverb is off by default."""
        try:
            calls = self.s_CountCalls(
                monkeypatch, StationaryPsdTracker, "m_update_and_extract_transient"
            )
            node = EchoCancellationNode(sample_rate=RATE)
            assert self.s_Play(node, 20)
            assert calls == []
            Dsp_Set_Node_Params(node, {AecParamKeys.DEREVERB_ENABLED: True})
            assert self.s_Play(node, 20)
            assert len(calls) == 20
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("off", "on"),
        [
            ({AecParamKeys.CANCEL_SPEAKER_LOOP: False}, {AecParamKeys.CANCEL_SPEAKER_LOOP: True}),
            ({AecParamKeys.RES_DEPTH_DB: 0.0}, {AecParamKeys.RES_DEPTH_DB: 18.0}),
        ],
    )
    def test_echo_spectra_rest_while_nothing_uses_them(
        self, monkeypatch: pytest.MonkeyPatch, off: dict[str, object], on: dict[str, object]
    ) -> None:
        """Only dereverb runs; what comes back is cleared once."""
        try:
            tracked = self.s_CountCalls(monkeypatch, ResidualEchoSuppressor, "m_track_spectra")
            node = EchoCancellationNode(sample_rate=RATE)
            Dsp_Set_Node_Params(node, {AecParamKeys.DEREVERB_ENABLED: True})
            assert self.s_Play(node, 20)
            Dsp_Set_Node_Params(node, off)
            assert self.s_Play(node, 40)  # the first ones still blend out
            tracked.clear()
            cleared = self.s_CountCalls(monkeypatch, ResidualEchoSuppressor, "m_reset")
            assert self.s_Play(node, 20)
            assert tracked == []
            Dsp_Set_Node_Params(node, on)
            assert self.s_Play(node, 20)
            assert len(tracked) == 20
            assert len(cleared) == 1
        except Exception:
            raise
        finally:
            pass

    def test_dereverb_comes_back_like_new(self) -> None:
        """The tail of a sound from before the pause must not lower the sound after it."""
        try:
            settings = replace(AecSettings(), m_dereverb_enabled=True)
            used = LateReverbSuppressor(RATE)
            fresh = LateReverbSuppressor(RATE)
            assert used.m_configure(RATE, settings) and fresh.m_configure(RATE, settings)
            rng = np.random.default_rng(8)
            gains = (
                np.ones(AecConstants.POST_BINS, dtype=np.float32),
                np.ones(AecConstants.POST_BINS, dtype=np.float32),
            )
            for level in np.geomspace(1e-6, 1.0, 60):
                loud = (level * rng.random(AecConstants.POST_BINS)).astype(np.float32)
                assert used.m_compute_gain(loud, 0.06, gains[0])
            assert used.m_configure(RATE, replace(settings, m_dereverb_enabled=False))
            assert not used.m_compute_gain(gains[1], 0.06, gains[0])
            assert used.m_configure(RATE, settings)
            for _ in range(20):
                quiet = (1e-3 * rng.random(AecConstants.POST_BINS)).astype(np.float32)
                assert used.m_compute_gain(quiet, 0.06, gains[0])
                assert fresh.m_compute_gain(quiet, 0.06, gains[1])
                np.testing.assert_array_equal(gains[0], gains[1])
        except Exception:
            raise
        finally:
            pass
