"""M10 S6-S8: click guards for live cutoff sweeps and slope changes (audit metric: HF energy)."""

from typing import Any

import numpy as np

from src.dsp_core import NodeConfigMode, TelemetryKeys
from src.dsp_nodes.highpass import HighPassFilterNode, HpfParamKeys, HpfTelemetryKeys
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.m10_hpf_test_constants import M10HpfTestConstants

WARM_S = 0.5
TAIL_S = 0.3
SKIP_S = 0.25


class TestHighPassTransients:
    """T-TR-01..05. Inputs are band-limited (40 + 150 Hz); every scenario sweeps switch phase."""

    @staticmethod
    def c_Node(**params: object) -> Any:
        """Build an Advanced-mode HighPassFilterNode with params."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            for key, value in params.items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RunSwitch(
        node: Any, key: str, value: object, phase: int
    ) -> tuple[np.ndarray, np.ndarray]:
        """Warm up, set key=value at the first block boundary after WARM_S, return (x, y)."""
        try:
            n = int((WARM_S + TAIL_S) * M10HpfTestConstants.FS)
            x = HpfClickMeter.s_LowBandSignal(
                M10HpfTestConstants.FS, n, phase, M10HpfTestConstants.SWITCH_PHASES
            )
            switch_block = int(WARM_S * M10HpfTestConstants.FS) // M10HpfTestConstants.BLOCK

            def on_block(i: int) -> bool:
                """Apply the parameter change at switch_block."""
                if i == switch_block:
                    assert node.m_set_parameter(key, value).m_is_ok()
                return True

            return x, HpfClickMeter.s_RunBlocks(
                node.m_process, x, M10HpfTestConstants.BLOCK, on_block
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_tr_01_downward_cutoff_jump_is_click_free(self) -> None:
        """T-TR-01: 300 -> 20 Hz jump <= -45 dBFS HF; worst case >= 12 dB below unramped worst."""
        try:
            skip = int(SKIP_S * M10HpfTestConstants.FS)
            for slope, order in (("12 dB/oct", 2), ("24 dB/oct", 4)):
                for q in (M10HpfTestConstants.BUTTERWORTH_Q, M10HpfTestConstants.MAX_Q):
                    worst = -300.0
                    ref_worst = -300.0
                    for ph in range(M10HpfTestConstants.SWITCH_PHASES):
                        node = self.c_Node(
                            **{
                                HpfParamKeys.CUTOFF: M10HpfTestConstants.MAX_CUTOFF_HZ,
                                HpfParamKeys.SLOPE: slope,
                                HpfParamKeys.Q_FACTOR: q,
                            }
                        )
                        x, y = self.c_RunSwitch(
                            node, HpfParamKeys.CUTOFF, M10HpfTestConstants.MIN_CUTOFF_HZ, ph
                        )
                        worst = max(
                            worst,
                            HpfClickMeter.s_HfClickDbfs(
                                y,
                                M10HpfTestConstants.FS,
                                M10HpfTestConstants.CLICK_HF_CUTOFF_HZ,
                                skip,
                            ),
                        )
                        if q == M10HpfTestConstants.BUTTERWORTH_Q:
                            at = (
                                int(WARM_S * M10HpfTestConstants.FS) // M10HpfTestConstants.BLOCK
                            ) * M10HpfTestConstants.BLOCK
                            ref = HpfClickMeter.s_AbruptSwitchReference(
                                x,
                                M10HpfTestConstants.FS,
                                order,
                                M10HpfTestConstants.MAX_CUTOFF_HZ,
                                M10HpfTestConstants.MIN_CUTOFF_HZ,
                                at,
                            )
                            ref_db = HpfClickMeter.s_HfClickDbfs(
                                ref,
                                M10HpfTestConstants.FS,
                                M10HpfTestConstants.CLICK_HF_CUTOFF_HZ,
                                skip,
                            )
                            ref_worst = max(ref_worst, ref_db)
                    if q == M10HpfTestConstants.BUTTERWORTH_Q:
                        gain = ref_worst - worst
                        assert gain >= M10HpfTestConstants.MIN_CLICK_IMPROVEMENT_DB, (
                            slope,
                            ref_worst,
                            worst,
                        )
                    assert worst <= M10HpfTestConstants.MAX_CUTOFF_JUMP_CLICK_DBFS, (
                        slope,
                        q,
                        worst,
                    )
        except Exception:
            raise
        finally:
            pass

    def test_t_tr_02_slider_drag_is_click_free(self) -> None:
        """T-TR-02: per-block slider drag (20->300 Hz in 0.5 s, 300->20 Hz in 50 ms)."""
        try:
            skip = int(SKIP_S * M10HpfTestConstants.FS)
            for f_from, f_to, dur_s in (
                (M10HpfTestConstants.MIN_CUTOFF_HZ, M10HpfTestConstants.MAX_CUTOFF_HZ, 0.5),
                (M10HpfTestConstants.MAX_CUTOFF_HZ, M10HpfTestConstants.MIN_CUTOFF_HZ, 0.05),
            ):
                for ph in range(0, M10HpfTestConstants.SWITCH_PHASES, 3):
                    node = self.c_Node(
                        **{HpfParamKeys.CUTOFF: f_from, HpfParamKeys.SLOPE: "18 dB/oct"}
                    )
                    n = int((WARM_S + dur_s + TAIL_S) * M10HpfTestConstants.FS)
                    x = HpfClickMeter.s_LowBandSignal(
                        M10HpfTestConstants.FS, n, ph, M10HpfTestConstants.SWITCH_PHASES
                    )
                    first = int(WARM_S * M10HpfTestConstants.FS) // M10HpfTestConstants.BLOCK
                    steps = max(1, int(dur_s * M10HpfTestConstants.FS) // M10HpfTestConstants.BLOCK)

                    path = {
                        first + j: float(f_from * (f_to / f_from) ** (j / steps))
                        for j in range(steps + 1)
                    }

                    def on_block(i: int, sched: dict = path, nd: Any = node) -> bool:
                        """Move the slider one step per block along a log path."""
                        if i in sched:
                            assert nd.m_set_parameter(HpfParamKeys.CUTOFF, sched[i]).m_is_ok()
                        return True

                    y = HpfClickMeter.s_RunBlocks(
                        node.m_process, x, M10HpfTestConstants.BLOCK, on_block
                    )
                    db = HpfClickMeter.s_HfClickDbfs(
                        y, M10HpfTestConstants.FS, M10HpfTestConstants.CLICK_HF_CUTOFF_HZ, skip
                    )
                    assert db <= M10HpfTestConstants.MAX_DRAG_CLICK_DBFS, (f_from, f_to, ph, db)
        except Exception:
            raise
        finally:
            pass

    def test_t_tr_03_slope_change_crossfade(self) -> None:
        """T-TR-03: slope changes: HF <= -50 dBFS and peak <= 1.1 x input peak at every phase."""
        try:
            skip = int(SKIP_S * M10HpfTestConstants.FS)
            pairs = (
                ("6 dB/oct", "24 dB/oct"),
                ("24 dB/oct", "6 dB/oct"),
                ("12 dB/oct", "18 dB/oct"),
                ("18 dB/oct", "12 dB/oct"),
            )
            for a, b in pairs:
                for ph in range(M10HpfTestConstants.SWITCH_PHASES):
                    node = self.c_Node(
                        **{
                            HpfParamKeys.CUTOFF: M10HpfTestConstants.DEFAULT_CUTOFF_HZ,
                            HpfParamKeys.SLOPE: a,
                        }
                    )
                    x, y = self.c_RunSwitch(node, HpfParamKeys.SLOPE, b, ph)
                    db = HpfClickMeter.s_HfClickDbfs(
                        y, M10HpfTestConstants.FS, M10HpfTestConstants.CLICK_HF_CUTOFF_HZ, skip
                    )
                    assert db <= M10HpfTestConstants.MAX_SLOPE_CLICK_DBFS, (a, b, ph, db)
                    assert float(
                        np.max(np.abs(y[skip:]))
                    ) <= M10HpfTestConstants.MAX_SLOPE_PEAK_RATIO * float(np.max(np.abs(x)))
        except Exception:
            raise
        finally:
            pass

    def test_t_tr_04_rapid_slope_toggles_latch(self) -> None:
        """T-TR-04: a slope change every block for 20 blocks stays finite and bounded (latch)."""
        try:
            node = self.c_Node(**{HpfParamKeys.CUTOFF: M10HpfTestConstants.DEFAULT_CUTOFF_HZ})
            x = HpfClickMeter.s_LowBandSignal(
                M10HpfTestConstants.FS, M10HpfTestConstants.FS, 0, M10HpfTestConstants.SWITCH_PHASES
            )

            def on_block(i: int) -> bool:
                """Toggle slope on each of the first 20 blocks after warm-up."""
                if 20 <= i < 40:
                    assert node.m_set_parameter(
                        HpfParamKeys.SLOPE, M10HpfTestConstants.SLOPES[i % 4]
                    ).m_is_ok()
                return True

            y = HpfClickMeter.s_RunBlocks(node.m_process, x, M10HpfTestConstants.BLOCK, on_block)
            assert np.all(np.isfinite(y))
            assert float(np.max(np.abs(y))) <= 2.0 * float(np.max(np.abs(x)))
        except Exception:
            raise
        finally:
            pass

    def test_t_tr_05_transition_length(self) -> None:
        """T-TR-05: is_slope_transitioning is true after a live slope change, false after 20 ms."""
        try:
            node = self.c_Node()
            block = np.zeros(M10HpfTestConstants.BLOCK // 2, dtype=np.float32)
            node.m_process(block)
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "24 dB/oct").m_is_ok()
            node.m_process(block)
            metrics = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert metrics[HpfTelemetryKeys.IS_SLOPE_TRANSITIONING] is True
            for _ in range(M10HpfTestConstants.SLOPE_XFADE_SAMPLES_48K // block.shape[0] + 1):
                node.m_process(block)
            metrics = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert metrics[HpfTelemetryKeys.IS_SLOPE_TRANSITIONING] is False
        except Exception:
            raise
        finally:
            pass
