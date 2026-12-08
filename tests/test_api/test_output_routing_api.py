"""OutputRoutingController + DeviceController virtual-input annotations (Task 21-002A)."""

from src.api import DeviceController, OutputRoutingConstants
from src.audio import MasterOutputConstants, MonitorOutputTarget
from src.config import SettingsJsonKeys
from tests.support.output_routing_rig import OutputRoutingRig

CABLE = OutputRoutingRig.CABLE
PHONES = OutputRoutingRig.PHONES
SCARLETT = OutputRoutingRig.SCARLETT


class TestOutputRoutingApi:
    """Defaults, master destination, server monitor, user flags and AEC filtering."""

    def test_defaults_none_destination_and_lists_auto_virtual(self) -> None:
        """Default destination is None, monitor is browser, VB-Cable is auto-listed."""
        try:
            rig = OutputRoutingRig()
            try:
                data = rig.m_ctrl.m_get_routing({}, {}).m_get_data()
                assert data is not None
                assert data[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == ""
                assert data[SettingsJsonKeys.MONITOR_OUTPUT_TARGET] == "browser"
                virt = data[OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS]
                assert isinstance(virt, list)
                assert [v["name"] for v in virt] == [CABLE]
                assert virt[0][OutputRoutingConstants.KEY_VIRTUAL_SOURCE] == "auto"
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_master_destination_opens_persists_and_clears(self) -> None:
        """Selecting VB-Cable opens a stereo stream and persists; '' closes it."""
        try:
            rig = OutputRoutingRig()
            try:
                data = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                status = data[OutputRoutingConstants.KEY_STATUS]
                assert isinstance(status, dict)
                master = status[MasterOutputConstants.KEY_MASTER]
                assert master[MasterOutputConstants.KEY_STATE] == "streaming"
                assert rig.m_factory.m_output_opens[-1][3] == 2
                glob = rig.m_store.m_get_document_snapshot().m_get_global_settings()
                assert glob.m_get_output_routing().m_get_master_output_device() == CABLE
                data = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: ""})
                status = data[OutputRoutingConstants.KEY_STATUS]
                assert isinstance(status, dict)
                assert (
                    status[MasterOutputConstants.KEY_MASTER][MasterOutputConstants.KEY_STATE]
                    == "none"
                )
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_missing_device_and_legacy_default(self) -> None:
        """An unknown name reports missing; the legacy 'VB-Cable In' reads as None."""
        try:
            rig = OutputRoutingRig()
            try:
                data = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: "Unplugged Cable"})
                status = data[OutputRoutingConstants.KEY_STATUS]
                assert isinstance(status, dict)
                assert (
                    status[MasterOutputConstants.KEY_MASTER][MasterOutputConstants.KEY_STATE]
                    == "missing"
                )
                data = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: "VB-Cable In"})
                assert data[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == ""
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_server_monitor_routes_engine_to_hardware(self) -> None:
        """monitor_output_target=hardware switches the engine target and opens the device."""
        try:
            rig = OutputRoutingRig()
            try:
                data = rig.m_put(
                    {
                        SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "hardware",
                        SettingsJsonKeys.MONITOR_DEVICE_NAME: PHONES,
                    }
                )
                assert rig.m_engine.m_get_config().m_get_monitor_target() == (
                    MonitorOutputTarget.HARDWARE_DEVICE
                )
                status = data[OutputRoutingConstants.KEY_STATUS]
                assert isinstance(status, dict)
                mon = status[MasterOutputConstants.KEY_MONITOR]
                assert mon[MasterOutputConstants.KEY_DEVICE] == PHONES
                assert mon[MasterOutputConstants.KEY_STATE] == "streaming"
                rig.m_put({SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "browser"})
                assert rig.m_engine.m_get_config().m_get_monitor_target() == (
                    MonitorOutputTarget.BROWSER_PAGE
                )
                assert not rig.m_engine.m_output_bus.m_get_monitor().m_is_active()
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_invalid_payloads_are_rejected(self) -> None:
        """Empty patch, bad target and non-list flags return errors."""
        try:
            rig = OutputRoutingRig()
            try:
                assert rig.m_ctrl.m_put_routing({}, {}).m_is_err()
                bad_target: dict[str, object] = {SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "disabled"}
                assert rig.m_ctrl.m_put_routing({}, bad_target).m_is_err()
                bad_flags: dict[str, object] = {SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: "x"}
                assert rig.m_ctrl.m_put_routing({}, bad_flags).m_is_err()
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_user_flags_annotate_devices(self) -> None:
        """A user-flagged output appears as virtual (user) in /api/devices and routing."""
        try:
            rig = OutputRoutingRig()
            try:
                data = rig.m_put({SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: [SCARLETT]})
                virt = data[OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS]
                assert isinstance(virt, list)
                sources = {v["name"]: v[OutputRoutingConstants.KEY_VIRTUAL_SOURCE] for v in virt}
                assert sources == {CABLE: "auto", SCARLETT: "user"}
                dev_ctrl = DeviceController(
                    rig.m_discovery, virtual_classifier=rig.m_ctrl.m_classify
                )
                payload = dev_ctrl.m_get_devices({}, {}).m_get_data()
                assert payload is not None
                outputs = payload["outputs"]
                assert isinstance(outputs, list)
                flags = {o["name"]: o[OutputRoutingConstants.KEY_IS_VIRTUAL] for o in outputs}
                assert flags[CABLE] and flags[SCARLETT] and not flags[PHONES]
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass
