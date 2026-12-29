"""M10 integration: the high-pass filter inside the real implemented-only pipeline and API."""

import time
from http import HTTPStatus
from pathlib import Path

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.audio import AudioEngineConstants
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import AudioNode, NodeIds
from src.dsp_graph import AudioPipelineService
from src.dsp_nodes.highpass import HpfParamKeys
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.hpf_response_probe import HpfResponseProbe
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_update_test_constants import LiveUpdateTestConstants as L
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.m10_review_constants import M10ReviewConstants as R
from tests.support.m11_gate_api_harness import M11GateApiHarness

pytestmark = pytest.mark.integration


class TestHighPassIntegration:
    """T-INT-01..05."""

    @staticmethod
    def c_Pipeline(hpf_enabled: bool) -> tuple[AudioPipelineService, AudioNode]:
        """Build the implemented-only pipeline with every other processor bypassed."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            nodes = {node.m_get_node_id(): node for node in graph.m_get_all_nodes()}
            for node_id, node in nodes.items():
                if node_id not in (NodeIds.INPUT, NodeIds.OUTPUT):
                    node.m_set_enabled(hpf_enabled and node_id == NodeIds.HPF)
            pipe = AudioPipelineService(graph_service=graph, sample_rate=K.FS, buffer_size=K.BLOCK)
            return pipe, nodes[NodeIds.HPF]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(pipe: AudioPipelineService, x: np.ndarray) -> np.ndarray:
        """Run x through the pipeline and return the master output."""
        try:

            def process(block: np.ndarray) -> np.ndarray:
                """Return the master buffer of one block."""
                return pipe.m_process_block(block.copy()).m_get_master_buffer()

            return HpfClickMeter.s_RunBlocks(process, x, K.BLOCK)
        except Exception:
            raise
        finally:
            pass

    def test_t_int_01_rumble_removed_in_pipeline(self) -> None:
        """T-INT-01: 30 Hz rumble drops >= 15 dB at the master output versus hpf bypassed."""
        try:
            x = HpfResponseProbe.s_Tone(R.RUMBLE_HZ, R.RUMBLE_AMP, K.FS, K.FS)
            rms = []
            for enabled in (False, True):
                pipe, _ = self.c_Pipeline(enabled)
                tail = self.c_Run(pipe, x)[K.FS // 2 :]
                rms.append(float(np.sqrt(np.mean(tail**2))))
            assert rms[1] > 0.0
            assert 20.0 * np.log10(rms[0] / rms[1]) >= R.MIN_RUMBLE_CUT_DB
        except Exception:
            raise
        finally:
            pass

    def test_t_int_02_bypass_toggle_in_pipeline_has_no_thump(self) -> None:
        """T-INT-02: bypass on then off in the running chain, silence in -> silence out."""
        try:
            pipe, node = self.c_Pipeline(True)
            self.c_Run(pipe, HpfClickMeter.s_LowBandSignal(K.FS, K.BLOCK * R.WARM_BLOCKS, 0, 1))
            silence = np.zeros(K.BLOCK * R.WARM_BLOCKS, dtype=np.float32)
            node.m_set_enabled(False)
            self.c_Run(pipe, silence)
            node.m_set_enabled(True)
            peak = float(np.max(np.abs(self.c_Run(pipe, silence))))
            assert peak < R.SILENCE_PEAK, peak
        except Exception:
            raise
        finally:
            pass

    def test_t_int_03_live_http_updates_cost_no_blocks(self, tmp_path: Path) -> None:
        """T-INT-03: slope / cutoff / Q PUTs while audio flows raise no DSP error."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h, L.REAL_TIME_BLOCK_S)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            codes: set[int] = set()
            deadline = time.monotonic() + R.LIVE_STRESS_S
            while time.monotonic() < deadline:
                for params in R.HPF_SEQUENCE:
                    body: dict[str, object] = {"params": params, "mode": "adv", "preview": True}
                    codes.add(h.m_request_json("PUT", R.NODE_PATH, body)[0])
            assert codes == {HTTPStatus.OK}
            assert feeder.m_stop(), "the feeder thread failed"
            assert feeder.m_wait_until_processed() == feeder.m_get_blocks_sent() > 0
            ring = h.m_engine.m_get_ring_metrics()[AudioEngineConstants.KEY_INPUT_RING]
            assert ring.m_get_overrun_count() == 0
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
            for node in h.m_graph.m_get_all_nodes():
                if node.m_get_node_id() == NodeIds.HPF:
                    assert node.m_get_fault_state().m_get_total_failures() == 0
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()

    def test_t_int_04_settings_export_import_round_trip(self, tmp_path: Path) -> None:
        """T-INT-04: exported hpf values restore the live node after it was changed."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            tuned: dict[str, object] = {
                HpfParamKeys.CUTOFF: 120.0,
                HpfParamKeys.SLOPE: "24 dB/oct",
                HpfParamKeys.Q_FACTOR: 1.5,
            }
            changed: dict[str, object] = {
                HpfParamKeys.CUTOFF: 65.0,
                HpfParamKeys.SLOPE: "6 dB/oct",
                HpfParamKeys.Q_FACTOR: 0.5,
            }
            code, _ = h.m_request_json("PUT", R.NODE_PATH, {"mode": "adv", "params": tuned})
            assert code == HTTPStatus.OK
            code, exported = h.m_request_json("GET", "/api/settings/export")
            assert code == HTTPStatus.OK
            code, _ = h.m_request_json("PUT", R.NODE_PATH, {"params": changed})
            assert code == HTTPStatus.OK
            document = exported["data"]["document"]
            code, _ = h.m_request_json("POST", "/api/settings/import", document)
            assert code == HTTPStatus.OK
            params = h.m_request_json("GET", R.NODE_PATH)[1]["data"]["params"]
            assert {key: params[key] for key in tuned} == tuned
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_t_int_05_slope_changed_while_stopped_is_audible_after_start(self) -> None:
        """T-INT-05: slope stepped 18 -> 24 -> 6 while idle, then the engine-start rate update."""
        try:
            pipe, node = self.c_Pipeline(True)
            self.c_Run(pipe, np.zeros(K.BLOCK, dtype=np.float32))
            for slope in ("24 dB/oct", "6 dB/oct"):
                assert node.m_set_parameter(HpfParamKeys.SLOPE, slope).m_is_ok()
            assert pipe.m_update_sample_rate(K.FS).m_is_ok()
            gain = HpfResponseProbe.s_MeasuredGainDb(
                node.m_process, K.DEFAULT_CUTOFF_HZ / 2.0, K.FS, K.BLOCK
            )
            assert abs(gain - K.HALF_FC_DB[0]) < R.GAIN_TOL_DB, gain
        except Exception:
            raise
        finally:
            pass
