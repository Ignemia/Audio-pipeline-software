"""Each echo canceller setting changes what the canceller does, not only what it stores."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys, AecTelemetryKeys, EchoCancellationNode
from tests.test_dsp.utils import Aec_Apply_Sparse_Rir, Dsp_Set_Node_Params


class TestAecSettingEffects:
    """Runs one echo scene with a low and a high value of a setting and compares."""

    @staticmethod
    def c_Node(table: dict[str, object]) -> EchoCancellationNode:
        """Advanced canceller, manual 20 ms delay, linear stage only unless the table says so."""
        try:
            node = EchoCancellationNode(sample_rate=48000)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            params: dict[str, object] = {
                AecParamKeys.DELAY_MODE: "manual",
                AecParamKeys.MANUAL_DELAY_MS: 20.0,
                AecParamKeys.DEREVERB_ENABLED: False,
                AecParamKeys.RES_DEPTH_DB: 0.0,
            }
            Dsp_Set_Node_Params(node, {**params, **table})
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Noise(seed: int, num_samples: int, level: float = 0.15) -> np.ndarray:
        """Seeded white noise."""
        try:
            rng = np.random.default_rng(seed)
            return rng.normal(0.0, level, size=num_samples).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(
        node: EchoCancellationNode, ref: np.ndarray, mic: np.ndarray
    ) -> tuple[np.ndarray, list[dict[str, object]]]:
        """Feed both signals in 128-sample blocks; return the output and each block's metrics."""
        try:
            blocks: list[np.ndarray] = []
            metrics: list[dict[str, object]] = []
            for idx in range(0, len(mic) - 127, 128):
                node.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                blocks.append(node.m_process(mic[idx : idx + 128]).copy())
                custom = node.m_get_telemetry().m_to_dict()["custom_metrics"]
                assert isinstance(custom, dict)
                metrics.append(dict(custom))
            assert node.m_get_fault_state().m_get_total_failures() == 0
            return np.concatenate(blocks), metrics
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PowerDb(signal: np.ndarray) -> float:
        """Mean power in dB."""
        try:
            return float(10.0 * np.log10(np.mean(np.square(signal)) + 1e-20))
        except Exception:
            raise
        finally:
            pass

    def test_canceller_learns_after_leaving_basic_mode_at_zero_strength(self) -> None:
        """Advanced mode uses the step size it shows, although Basic had the canceller off."""
        try:
            node = self.c_Node({})
            assert node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_set_parameter(AecParamKeys.AEC_STRENGTH, 0.0).m_is_ok()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            ref = self.c_Noise(7, 48000 * 3)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=960)
            out, _ = self.c_Run(node, ref, mic)
            assert self.c_PowerDb(mic[-48000:]) - self.c_PowerDb(out[-48000:]) > 15.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("first", [20.0, "auto"])
    def test_a_new_manual_delay_learns_from_the_start(self, first: object) -> None:
        """What was learned at the old delay is dropped: it would hold up the new learning."""
        try:
            if first == "auto":
                node = self.c_Node({AecParamKeys.DELAY_MODE: "auto"})
            else:
                node = self.c_Node({AecParamKeys.MANUAL_DELAY_MS: first})
            ref = self.c_Noise(7, 48000 * 4)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=2400)
            learned = 48000 * 2
            self.c_Run(node, ref[:learned], mic[:learned])
            assert node.m_set_parameter(AecParamKeys.MANUAL_DELAY_MS, 5.0).m_is_ok()
            assert node.m_set_parameter(AecParamKeys.DELAY_MODE, "manual").m_is_ok()
            out, _ = self.c_Run(node, ref[learned:], mic[learned:])
            soon = slice(19200, 24000)  # 0.4 to 0.5 s after the change
            removed = self.c_PowerDb(mic[learned:][soon]) - self.c_PowerDb(out[soon])
            assert removed > 7.0, removed
        except Exception:
            raise
        finally:
            pass

    def test_tail_length_decides_whether_a_200_ms_echo_is_reached(self) -> None:
        """A 32 ms tail leaves a 200 ms echo alone, a 256 ms tail removes it."""
        try:
            ref = self.c_Noise(7, 48000 * 3)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=9600)
            removed: dict[float, float] = {}
            for tail_ms in (32.0, 256.0):
                node = self.c_Node(
                    {AecParamKeys.TAIL_MS: tail_ms, AecParamKeys.MANUAL_DELAY_MS: 0.0}
                )
                out, _ = self.c_Run(node, ref, mic)
                removed[tail_ms] = self.c_PowerDb(mic[-48000:]) - self.c_PowerDb(out[-48000:])
            assert removed[32.0] < 3.0, removed
            assert removed[256.0] > 15.0, removed
        except Exception:
            raise
        finally:
            pass

    def test_gain_floor_limits_how_much_the_post_filter_removes(self) -> None:
        """A -6 dB floor caps the post filter at 6 dB, a -60 dB floor lets it take far more."""
        try:
            ref = self.c_Noise(7, 48000 * 3)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=960)
            linear, _ = self.c_Run(self.c_Node({}), ref, mic)
            level: dict[float, float] = {}
            for floor_db in (-60.0, -6.0):
                node = self.c_Node(
                    {AecParamKeys.RES_DEPTH_DB: 36.0, AecParamKeys.GAIN_FLOOR_DB: floor_db}
                )
                out, _ = self.c_Run(node, ref, mic)
                level[floor_db] = self.c_PowerDb(out[-48000:])
            assert self.c_PowerDb(linear[-48000:]) - level[-6.0] <= 6.5, level
            assert level[-6.0] - level[-60.0] > 10.0, level
        except Exception:
            raise
        finally:
            pass

    def test_dtd_sensitivity_decides_whether_a_quiet_talker_counts(self) -> None:
        """The same near-end noise is double talk at sensitivity 0.9 and not at 0.1."""
        try:
            ref = self.c_Noise(7, 48000 * 3)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=960)
            mic[96000:] += self.c_Noise(9, 48000, level=0.2)
            share: dict[float, float] = {}
            for sensitivity in (0.1, 0.9):
                node = self.c_Node({AecParamKeys.DTD_SENSITIVITY: sensitivity})
                _, metrics = self.c_Run(node, ref, mic)
                flags = [bool(m[AecTelemetryKeys.DTD_ACTIVE]) for m in metrics[96000 // 128 :]]
                share[sensitivity] = sum(flags) / len(flags)
            assert share[0.1] < 0.05, share
            assert share[0.9] > 0.9, share
        except Exception:
            raise
        finally:
            pass

    def test_divergence_guard_recovers_from_a_changed_echo_path(self) -> None:
        """When the echo turns around, only the guarded canceller resets and gets quieter."""
        try:
            ref = self.c_Noise(7, 48000 * 3)
            mic = Aec_Apply_Sparse_Rir(ref, delay_samples=960)
            mic[96000:] *= -0.5
            resets: dict[bool, float] = {}
            level: dict[bool, float] = {}
            for guard in (True, False):
                node = self.c_Node({AecParamKeys.DIVERGENCE_GUARD: guard})
                out, metrics = self.c_Run(node, ref, mic)
                resets[guard] = float(str(metrics[-1][AecTelemetryKeys.DIVERGENCE_RESETS]))
                level[guard] = self.c_PowerDb(out[96000:120000])
            assert resets[True] >= 1.0
            assert resets[False] == 0.0
            assert level[False] - level[True] > 2.0, level
        except Exception:
            raise
        finally:
            pass

    def test_early_reflection_time_delays_the_start_of_dereverb(self) -> None:
        """40 to 60 ms into a burst, dereverb already acts with 20 ms but not yet with 60 ms."""
        try:
            noise = self.c_Noise(7, 48000 * 3, level=0.2)
            gate = (np.arange(noise.shape[0]) % 24000) < 4800
            burst = (noise * gate).astype(np.float32)
            starts = range(48000, 120000, 24000)
            change: dict[float, float] = {}
            for early_ms in (20.0, 60.0):
                node = self.c_Node(
                    {
                        AecParamKeys.CANCEL_SPEAKER_LOOP: False,
                        AecParamKeys.DEREVERB_ENABLED: True,
                        AecParamKeys.DEREVERB_STRENGTH: 100.0,
                        AecParamKeys.ROOM_RT60_MS: 600.0,
                        AecParamKeys.EARLY_REFLECT_MS: early_ms,
                    }
                )
                out, _ = self.c_Run(node, burst, burst)
                lat = node.m_get_latency_samples()
                wet = np.concatenate([out[s + lat + 1920 : s + lat + 2880] for s in starts])
                dry = np.concatenate([burst[s + 1920 : s + 2880] for s in starts])
                change[early_ms] = self.c_PowerDb(wet) - self.c_PowerDb(dry)
            assert change[60.0] - change[20.0] > 0.5, change
        except Exception:
            raise
        finally:
            pass
