"""OutputRoutingController + DeviceController virtual-input annotations (Task 21-002A)."""

import json
import urllib.request
from typing import Any

import pytest

from src.api import (
    ApiRouter,
    DeviceController,
    HttpControlServerService,
    OutputRoutingConstants,
)
from src.audio import MonitorOutputTarget, OutputSinkJsonKeys
from src.config import SettingsJsonKeys, StateStoreConstants
from src.dsp_core import ServiceResult, StatusCode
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
                master = status[OutputSinkJsonKeys.MASTER]
                assert master[OutputSinkJsonKeys.STATE] == "streaming"
                assert rig.m_factory.m_output_opens[-1][3] == 2
                glob = rig.m_store.m_get_document_snapshot().m_get_global_settings()
                assert glob.m_get_output_routing().m_get_master_output_device() == CABLE
                data = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: ""})
                status = data[OutputRoutingConstants.KEY_STATUS]
                assert isinstance(status, dict)
                assert (
                    status[OutputSinkJsonKeys.MASTER][OutputSinkJsonKeys.STATE]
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
                    status[OutputSinkJsonKeys.MASTER][OutputSinkJsonKeys.STATE]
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
                mon = status[OutputSinkJsonKeys.MONITOR]
                assert mon[OutputSinkJsonKeys.DEVICE] == PHONES
                assert mon[OutputSinkJsonKeys.STATE] == "streaming"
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

    def test_monitor_on_an_unplugged_device_falls_back_to_the_default_output(self) -> None:
        """The saved name is kept; the sound goes to the default output meanwhile."""
        try:
            rig = OutputRoutingRig()
            try:
                default = next(
                    d.m_get_name()
                    for d in rig.m_discovery.m_get_output_devices()
                    if d.m_is_default()
                )
                data = rig.m_put(
                    {
                        SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "hardware",
                        SettingsJsonKeys.MONITOR_DEVICE_NAME: "Unplugged Headphones",
                    }
                )
                assert data[SettingsJsonKeys.MONITOR_DEVICE_NAME] == "Unplugged Headphones"
                status: Any = data[OutputRoutingConstants.KEY_STATUS]
                mon = status[OutputSinkJsonKeys.MONITOR]
                assert mon[OutputSinkJsonKeys.STATE] == "streaming"
                assert mon[OutputSinkJsonKeys.DEVICE] == default
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_a_device_name_that_is_not_text_is_refused(self) -> None:
        """Nothing is saved or switched."""
        try:
            rig = OutputRoutingRig()
            try:
                before = rig.m_store.m_get_state_dict()
                patch: dict[str, object] = {
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "hardware",
                    SettingsJsonKeys.MONITOR_DEVICE_NAME: 5,
                }
                res = rig.m_ctrl.m_put_routing({}, patch)
                assert res.m_get_code() == StatusCode.INVALID_PARAMETER
                assert res.m_get_message() == StateStoreConstants.MSG_MONITOR_NAME_STR
                assert rig.m_store.m_get_state_dict() == before
                assert not rig.m_engine.m_output_bus.m_get_monitor().m_is_active()
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_a_routing_the_store_refuses_is_not_applied(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The store's answer is passed on and no stream is opened."""
        try:
            rig = OutputRoutingRig()
            try:
                monkeypatch.setattr(
                    rig.m_store,
                    "m_update_document",
                    lambda _change, _saving: ServiceResult.s_Err(
                        "disk full", code=StatusCode.ERROR
                    ),
                )
                res = rig.m_ctrl.m_put_routing(
                    {}, {SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE}
                )
                assert (res.m_get_code(), res.m_get_message()) == (StatusCode.ERROR, "disk full")
                assert not rig.m_engine.m_output_bus.m_get_master().m_is_active()
                data: Any = rig.m_ctrl.m_get_routing({}, {}).m_get_data()
                assert data[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == ""
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_routing_round_trip_over_http(self) -> None:
        """PUT then GET /api/output-routing on a live loopback server."""
        try:
            rig = OutputRoutingRig()
            router = ApiRouter()
            assert rig.m_ctrl.m_register_routes(router)
            server = HttpControlServerService(host="127.0.0.1", port=0, api_router=router)
            try:
                assert server.m_start().m_is_ok()
                url = f"{server.m_get_server_url()}/api/output-routing"
                body = json.dumps({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE}).encode()
                put = urllib.request.Request(
                    url, data=body, method="PUT", headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(put, timeout=5) as reply:
                    assert reply.status == 200
                with urllib.request.urlopen(url, timeout=5) as reply:
                    data = json.loads(reply.read())["data"]
                assert data[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == CABLE
                status = data[OutputRoutingConstants.KEY_STATUS][OutputSinkJsonKeys.MASTER]
                assert status[OutputSinkJsonKeys.STATE] == "streaming"
            finally:
                server.m_stop()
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
                    rig.m_discovery, virtual_classifier=rig.m_routing.m_classify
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
