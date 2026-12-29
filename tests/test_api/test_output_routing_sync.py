"""Output routing stays consistent across settings replace/reset/import and device refresh."""

from src.api import OutputRoutingConstants, OutputRoutingController
from src.audio import (
    MasterOutputConstants,
    MonitorOutputTarget,
    OutputSinkJsonKeys,
    OutputSinkState,
)
from src.config import (
    SettingsDocumentReader,
    SettingsJsonKeys,
)
from tests.support.output_routing_rig import OutputRoutingRig

CABLE = OutputRoutingRig.CABLE
PHONES = OutputRoutingRig.PHONES
MIC = OutputRoutingRig.MIC
K = MasterOutputConstants


class TestOutputRoutingSync:
    """D1 error reason, idempotent re-apply, refresh hooks, settings replace/reset/import."""

    @staticmethod
    def s_Sink(rig: OutputRoutingRig, key: str) -> dict[str, object]:
        """Return one sink's status dictionary from GET /api/output-routing."""
        try:
            data = rig.m_ctrl.m_get_routing({}, {}).m_get_data()
            assert data is not None
            status = data[OutputRoutingConstants.KEY_STATUS]
            assert isinstance(status, dict)
            sink = status[key]
            assert isinstance(sink, dict)
            return sink
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RouteAll(rig: OutputRoutingRig) -> int:
        """Stream the master into the cable and monitor on the headphones; return output opens."""
        try:
            rig.m_put(
                {
                    SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE,
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "hardware",
                    SettingsJsonKeys.MONITOR_DEVICE_NAME: PHONES,
                }
            )
            return len(rig.m_factory.m_output_opens)
        except Exception:
            raise
        finally:
            pass

    def test_recording_device_destination_reports_error_reason(self) -> None:
        """D1: a flagged recording device stays selected but reports error with the reason."""
        try:
            rig = OutputRoutingRig()
            try:
                rig.m_put(
                    {
                        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: [MIC],
                        SettingsJsonKeys.MASTER_OUTPUT_DEVICE: MIC,
                    }
                )
                master = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)
                assert master[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
                assert master[OutputSinkJsonKeys.MESSAGE] == K.MSG_RECORDING_DEVICE
                assert master[OutputSinkJsonKeys.DEVICE] == MIC
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_reapply_keeps_open_streams(self) -> None:
        """Re-applying unchanged routing does not reopen streaming sinks (no audible glitch)."""
        try:
            rig = OutputRoutingRig()
            try:
                opens = self.s_RouteAll(rig)
                assert rig.m_routing.m_apply_saved()
                assert len(rig.m_factory.m_output_opens) == opens
                state = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
                state = self.s_Sink(rig, OutputSinkJsonKeys.MONITOR)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_device_refresh_closes_before_reinit_and_reopens_after(self) -> None:
        """POST /api/devices/refresh closes sinks before PortAudio re-init, reopens them after."""
        try:
            rig = OutputRoutingRig()
            try:
                rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                first = rig.m_factory.m_last_output_stream
                calls_before = rig.m_backend.m_refresh_calls
                assert rig.m_devices.m_refresh_devices({}, {}).m_is_ok()
                assert rig.m_backend.m_refresh_calls == calls_before + 1
                assert first is not None and first.m_closed
                assert rig.m_factory.m_last_output_stream is not first
                state = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_settings_replace_without_routing_keys_keeps_routing(self) -> None:
        """A full PUT /api/settings that omits routing keys keeps the destination and monitor."""
        try:
            rig = OutputRoutingRig()
            try:
                opens = self.s_RouteAll(rig)
                doc = rig.m_store.m_get_document_snapshot().m_to_dict()
                raw_glob = doc[SettingsJsonKeys.GLOBAL]
                assert isinstance(raw_glob, dict)
                glob = dict(raw_glob)
                for key in OutputRoutingController.WRITABLE:
                    glob.pop(key, None)
                doc[SettingsJsonKeys.GLOBAL] = glob
                res = rig.m_settings.m_replace_settings({}, {"settings": doc})
                assert res.m_is_ok(), res.m_get_message()
                routing = rig.m_store.m_get_document_snapshot().m_get_global_settings()
                kept = routing.m_get_output_routing()
                assert kept.m_get_master_output_device() == CABLE
                assert kept.m_get_monitor_output_target() == MonitorOutputTarget.HARDWARE_DEVICE
                assert routing.m_get_monitor_device_name() == PHONES
                assert rig.m_engine.m_get_config().m_get_monitor_target() == (
                    MonitorOutputTarget.HARDWARE_DEVICE
                )
                assert len(rig.m_factory.m_output_opens) == opens
                state = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.STREAMING.value
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_settings_reset_closes_sinks_and_restores_browser_monitor(self) -> None:
        """Factory reset clears routing, closes both sinks, returns the monitor to the browser."""
        try:
            rig = OutputRoutingRig()
            try:
                self.s_RouteAll(rig)
                assert rig.m_settings.m_reset_settings({}, {}).m_is_ok()
                data = rig.m_ctrl.m_get_routing({}, {}).m_get_data()
                assert data is not None
                assert data[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == ""
                assert data[SettingsJsonKeys.MONITOR_OUTPUT_TARGET] == "browser"
                state = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.NONE.value
                state = self.s_Sink(rig, OutputSinkJsonKeys.MONITOR)[OutputSinkJsonKeys.STATE]
                assert state == OutputSinkState.NONE.value
                assert rig.m_engine.m_get_config().m_get_monitor_target() == (
                    MonitorOutputTarget.BROWSER_PAGE
                )
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_imported_routing_is_applied_live(self) -> None:
        """Importing a document with a destination and server monitor applies both at once."""
        try:
            rig = OutputRoutingRig()
            try:
                raw = rig.m_store.m_get_document_snapshot().m_to_dict()
                raw_glob = raw[SettingsJsonKeys.GLOBAL]
                assert isinstance(raw_glob, dict)
                glob = dict(raw_glob)
                glob[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] = CABLE
                glob[SettingsJsonKeys.MONITOR_OUTPUT_TARGET] = "hardware"
                glob[SettingsJsonKeys.MONITOR_DEVICE_NAME] = PHONES
                raw[SettingsJsonKeys.GLOBAL] = glob
                document = SettingsDocumentReader.s_ReadComplete(raw).m_get_data()
                assert document is not None
                assert rig.m_apply.m_apply_imported_document(document).m_is_ok()
                master = self.s_Sink(rig, OutputSinkJsonKeys.MASTER)
                assert master[OutputSinkJsonKeys.STATE] == OutputSinkState.STREAMING.value
                assert master[OutputSinkJsonKeys.DEVICE] == CABLE
                device = self.s_Sink(rig, OutputSinkJsonKeys.MONITOR)[OutputSinkJsonKeys.DEVICE]
                assert device == PHONES
                assert rig.m_engine.m_get_config().m_get_monitor_target() == (
                    MonitorOutputTarget.HARDWARE_DEVICE
                )
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass
