"""T-ORR-01..05: write gate, atomic refresh, recording devices, sticky stop, reconnect pass."""

import threading

import numpy as np
import pytest

from src.api import OutputRoutingConstants, OutputRoutingController
from src.audio import AudioDeviceInfo, MasterOutputConstants, OutputSinkJsonKeys, OutputSinkState
from src.config import SettingsJsonKeys
from src.dsp_core import ServiceResult
from tests.support.output_routing_rig import OutputRoutingRig
from tests.support.wait_reporting_lock import WaitReportingLock

CABLE = OutputRoutingRig.CABLE
SCARLETT = OutputRoutingRig.SCARLETT
MIC = OutputRoutingRig.MIC
K = MasterOutputConstants


class TestOutputRoutingRobustness:
    """Plan m21_output_routing_robustness_plan.md §3."""

    @staticmethod
    def s_Master(rig: OutputRoutingRig) -> dict[str, object]:
        """Return the master sink's status dictionary from GET /api/output-routing."""
        try:
            data = rig.m_ctrl.m_get_routing({}, {}).m_get_data()
            assert data is not None
            status = data[OutputRoutingConstants.KEY_STATUS]
            assert isinstance(status, dict)
            sink = status[OutputSinkJsonKeys.MASTER]
            assert isinstance(sink, dict)
            return sink
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SavedMaster(rig: OutputRoutingRig) -> str:
        """Return the persisted master-output destination."""
        try:
            glob = rig.m_store.m_get_document_snapshot().m_get_global_settings()
            return glob.m_get_output_routing().m_get_master_output_device()
        except Exception:
            raise
        finally:
            pass

    def test_routing_put_waits_for_settings_replace(self) -> None:
        """T-ORR-01: a routing PUT issued during a settings replace lands after it, not lost."""
        try:
            gate = WaitReportingLock()
            rig = OutputRoutingRig(write_lock=gate)
            try:
                doc = rig.m_store.m_get_document_snapshot().m_to_dict()
                raw_glob = doc[SettingsJsonKeys.GLOBAL]
                assert isinstance(raw_glob, dict)
                glob = dict(raw_glob)
                for key in OutputRoutingController.WRITABLE:
                    glob.pop(key, None)
                doc[SettingsJsonKeys.GLOBAL] = glob
                put_done = threading.Event()

                def put_master_device() -> bool:
                    """Issue a routing PUT for the virtual cable device."""
                    rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                    put_done.set()
                    return True

                worker = threading.Thread(target=put_master_device, daemon=True)
                with rig.m_lock:
                    worker.start()
                    assert gate.m_waiting.wait(10.0), "routing PUT must wait for the gate"
                    assert not put_done.is_set()
                    res = rig.m_settings.m_replace_settings({}, {"settings": doc})
                    assert res.m_is_ok(), res.m_get_message()
                    assert self.s_SavedMaster(rig) == ""
                worker.join(5.0)
                assert put_done.is_set()
                assert self.s_SavedMaster(rig) == CABLE
                state = self.s_Master(rig)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_refresh_reopens_sinks_when_scan_raises(self) -> None:
        """T-ORR-02: a failing scan inside the refresh guard still re-opens the sinks."""
        try:
            rig = OutputRoutingRig()
            try:
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                first = rig.m_factory.m_last_output_stream

                def failing_scan() -> ServiceResult[list[AudioDeviceInfo]]:
                    """Raise RuntimeError to simulate a failed device scan."""
                    raise RuntimeError("scan failed")

                with pytest.raises(RuntimeError):
                    rig.m_routing.m_run_refresh(failing_scan)
                assert first is not None and first.m_closed
                assert rig.m_factory.m_last_output_stream is not first
                state = self.s_Master(rig)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("name", "flag", "state"),
        [
            (SCARLETT, False, OutputSinkState.STREAMING.value),
            (MIC, True, OutputSinkState.ERROR.value),
            ("No Such Device", True, OutputSinkState.MISSING.value),
        ],
    )
    def test_destination_classification(self, name: str, flag: bool, state: str) -> None:
        """T-ORR-03: both directions -> streaming; input-only -> error; unknown -> missing."""
        try:
            rig = OutputRoutingRig()
            try:
                payload: dict[str, object] = {SettingsJsonKeys.MASTER_OUTPUT_DEVICE: name}
                if flag:
                    payload[SettingsJsonKeys.USER_VIRTUAL_OUTPUTS] = [name]
                rig.m_put(payload)
                master = self.s_Master(rig)
                assert master[OutputSinkJsonKeys.STATE] == state
                assert master[OutputSinkJsonKeys.DEVICE] == name
                sink = rig.m_engine.m_get_output_bus().m_get_master()
                assert not sink.m_is_retryable()
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_stopped_stream_is_sticky_and_stops_pushes(self) -> None:
        """T-ORR-04: a device-stopped stream becomes a closed, retryable error; push is a no-op."""
        try:
            rig = OutputRoutingRig()
            try:
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                stream = rig.m_factory.m_last_output_stream
                assert stream is not None
                stream.m_stop()
                sink = rig.m_engine.m_get_output_bus().m_get_master()
                for _ in range(K.STOPPED_CONFIRM_CHECKS - 1):
                    assert not sink.m_close_if_stopped()
                    assert not stream.m_closed and not sink.m_is_retryable()
                assert sink.m_close_if_stopped()
                assert not sink.m_close_if_stopped()
                assert stream.m_closed
                assert sink.m_is_retryable()
                master = self.s_Master(rig)
                assert master[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
                assert master[OutputSinkJsonKeys.MESSAGE] == K.MSG_STREAM_STOPPED
                assert master[OutputSinkJsonKeys.DEVICE] == CABLE
                assert sink.m_push_block(np.zeros(256, dtype=np.float32)) == 0
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_retry_pass_reopens_stopped_sink_only(self) -> None:
        """T-ORR-05: reconnect re-opens a stopped sink; recording devices are never retried."""
        try:
            rig = OutputRoutingRig()
            try:
                assert rig.m_routing.m_retry_failed() == 0
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                stream = rig.m_factory.m_last_output_stream
                assert stream is not None
                stream.m_stop()
                opens = len(rig.m_factory.m_output_opens)
                for _ in range(K.STOPPED_CONFIRM_CHECKS - 1):
                    assert rig.m_routing.m_retry_failed() == 0
                assert rig.m_routing.m_retry_failed() == 1
                assert len(rig.m_factory.m_output_opens) == opens + 1
                state = self.s_Master(rig)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
                assert rig.m_routing.m_retry_failed() == 0
                rig.m_put(
                    {
                        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: [MIC],
                        SettingsJsonKeys.MASTER_OUTPUT_DEVICE: MIC,
                    }
                )
                assert rig.m_routing.m_retry_failed() == 0
                assert self.s_Master(rig)[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_failed_open_is_retried_until_it_succeeds(self) -> None:
        """T-ORR-05b: an open failure is retryable and the pass recovers once the device opens."""
        try:
            rig = OutputRoutingRig()
            try:
                cable_idx = len(rig.m_backend.m_devices) - 1
                rig.m_factory.m_fail_device_indices.add(cable_idx)
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                assert self.s_Master(rig)[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
                assert rig.m_routing.m_retry_failed() == 1
                assert self.s_Master(rig)[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
                rig.m_factory.m_fail_device_indices.discard(cable_idx)
                assert rig.m_routing.m_retry_failed() == 1
                state = self.s_Master(rig)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
                assert rig.m_routing.m_retry_failed() == 0
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_a_crashing_reconnect_pass_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A pass that fails must not answer 0, or the supervisor never backs off."""
        rig = OutputRoutingRig()
        try:

            def Break_Bus() -> object:
                """Fail where the pass reads the sinks."""
                try:
                    raise OSError("bus gone")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(rig.m_engine.m_get_output_bus(), "m_get_master", Break_Bus)
            with pytest.raises(RuntimeError, match="bus gone"):
                rig.m_routing.m_retry_failed()
        except Exception:
            raise
        finally:
            rig.m_close()
