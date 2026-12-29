"""Engine reconfigure, loopback arming and gate calibration under live audio (plan 12-003 S5).

Audit-first probe for the KD-004 residual targets: ``AudioEngineService.m_reconfigure`` (which
also drives ``LoopbackReferenceService.m_update_sample_rate``), loopback arming/retargeting and
the gate calibration hand-off, all driven over HTTP while the mock mic keeps feeding blocks.
"""

import time
from http import HTTPStatus
from pathlib import Path

from src.api import ApiResponseKeys
from src.config import SettingsJsonKeys
from tests.support.api_harness import ApiHarness
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_update_test_constants import LiveUpdateTestConstants
from tests.support.reconfigure_race_constants import ReconfigureRaceConstants as C


class TestLiveEngineReconfigureRaceApi:
    """Repeated engine reconfigure while audio flows raises no DSP error and keeps the worker."""

    @staticmethod
    def c_WaitForBlocks(h: ApiHarness, after: int) -> bool:
        """Wait until the worker has processed blocks beyond ``after``."""
        try:
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            while time.monotonic() < deadline:
                if h.m_engine.m_get_blocks_processed() > after:
                    return True
                time.sleep(C.POLL_S)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_reconfigure_under_live_audio_keeps_processing_without_errors(
        self, tmp_path: Path
    ) -> None:
        """T-M12-003-03: reconfigure + loopback arming + calibration under audio: 0 DSP errors."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h, C.FEED_SLEEP_S)
        try:
            assert h.m_engine.m_start().m_is_ok()
            assert feeder.m_start()
            codes: set[int] = set()
            for cycle in range(C.RECONFIGURE_CYCLES):
                buffer = C.BUFFERS[cycle % len(C.BUFFERS)]
                codes.add(h.m_request_json("PUT", C.GLOBAL_PATH, {"buffer": buffer})[0])
                assert h.m_engine.m_get_config().m_get_buffer_size_samples() == buffer
                armed = cycle % 2 == 0
                codes.add(
                    h.m_request_json(
                        "POST",
                        C.LOOPBACK_PATH,
                        {
                            ApiResponseKeys.DEVICE_ID: C.LOOPBACK_DEVICE,
                            SettingsJsonKeys.ENABLED: armed,
                        },
                    )[0]
                )
                codes.add(
                    h.m_request_json("POST", C.CALIBRATE_PATH, {"duration_ms": C.CAL_DURATION_MS})[
                        0
                    ]
                )
                codes.add(h.m_request_json("GET", C.GATE_NODE_PATH)[0])
                assert self.c_WaitForBlocks(h, h.m_engine.m_get_blocks_processed())

            assert codes == {HTTPStatus.OK}
            assert h.m_engine.m_is_running()
            worker = h.m_engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            try:
                feeder.m_stop()  # raises when the feeder thread failed
            finally:
                h.m_shutdown()
