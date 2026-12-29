"""Engine reconfigure, loopback arming and gate calibration under live audio (plan 12-003 S5).

Audit-first probe for the KD-004 residual targets: ``AudioEngineService.m_reconfigure`` (which
also drives ``LoopbackReferenceService.m_update_sample_rate``), loopback arming/retargeting and
the gate calibration hand-off, all driven over HTTP while the mock mic keeps feeding blocks.
"""

import threading
import time
from http import HTTPStatus
from pathlib import Path

import numpy as np

from src.api import ApiResponseKeys
from src.config import SettingsJsonKeys
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.reconfigure_race_constants import ReconfigureRaceConstants as C


class TestLiveEngineReconfigureRaceApi:
    """Repeated engine reconfigure while audio flows raises no DSP error and keeps the worker."""

    @staticmethod
    def c_FeedLoop(h: M11GateApiHarness, stop: threading.Event) -> bool:
        """Feed tone blocks into whichever mock input stream is current (it changes per restart)."""
        try:
            idx = 0
            while not stop.is_set():
                stream = h.m_stream_factory.m_last_stream
                if stream is not None:
                    t = (np.arange(C.BLOCK) + idx * C.BLOCK) / C.SAMPLE_RATE
                    block = (C.AMP * np.sin(2 * np.pi * C.TONE_HZ * t)).astype(np.float32)
                    stream.m_inject_samples(block.reshape(-1, 1))
                    idx += 1
                time.sleep(C.FEED_SLEEP_S)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitForBlocks(h: M11GateApiHarness, after: int) -> bool:
        """Wait until the worker has processed blocks beyond ``after``."""
        try:
            deadline = time.monotonic() + C.SETTLE_S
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
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        stop = threading.Event()
        feeder = threading.Thread(target=self.c_FeedLoop, args=(h, stop), daemon=True)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.start()
            time.sleep(C.WARMUP_S)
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
            stop.set()
            try:
                if feeder.ident is not None:
                    feeder.join(timeout=C.JOIN_S)
            finally:
                h.m_shutdown()
