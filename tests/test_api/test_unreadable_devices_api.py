"""FUNC-R3-01: devices that cannot be read are not "no devices", and a chosen output waits."""

from unittest.mock import Mock

import pytest

from src.api import OutputRoutingConstants
from src.audio import DeviceConstants, OutputSinkJsonKeys, OutputSinkState
from src.config import SettingsJsonKeys
from src.dsp_core import ServiceResult
from tests.support.output_routing_rig import OutputRoutingRig

CABLE = OutputRoutingRig.CABLE
PROBLEM = DeviceConstants.MSG_NO_DEVICE_RECORDS


class TestUnreadableDevicesApi:
    """The rig starts without a list of devices, as after a start in which Windows was busy."""

    @staticmethod
    def c_Master(rig: OutputRoutingRig) -> tuple[object, object, object]:
        """Return state, retry flag and message of the master output."""
        try:
            sink = rig.m_engine.m_get_output_bus().m_get_master().m_get_status_dict()
            return (
                sink[OutputSinkJsonKeys.STATE],
                sink[OutputSinkJsonKeys.RETRYABLE],
                sink[OutputSinkJsonKeys.MESSAGE],
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("failing", ["m_query_devices", "m_query_host_apis"])
    def test_a_chosen_output_waits_until_the_devices_can_be_read(
        self, monkeypatch: pytest.MonkeyPatch, failing: str
    ) -> None:
        """Every list says why it is not there; the output opens once Windows answers."""
        rig = OutputRoutingRig()
        try:
            devices, rig.m_backend.m_devices = rig.m_backend.m_devices, []
            assert rig.m_discovery.m_restart_backend_and_scan().m_is_ok()
            answer = [] if failing == "m_query_host_apis" else ServiceResult.s_Err("busy")
            with monkeypatch.context() as patch:
                patch.setattr(rig.m_backend, failing, Mock(return_value=answer))
                listed = rig.m_devices.m_get_devices({}, {})
                assert listed.m_is_err() and listed.m_get_message() == PROBLEM
                routed = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
                assert routed[SettingsJsonKeys.MASTER_OUTPUT_DEVICE] == CABLE
                assert routed[OutputRoutingConstants.KEY_DEVICE_PROBLEM] == PROBLEM
                assert OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS not in routed
                for _ in range(2):
                    state, is_retried, message = self.c_Master(rig)
                    assert (state, is_retried) == (OutputSinkState.ERROR.value, True)
                    assert str(message).startswith(f"{PROBLEM}. ")
                    assert rig.m_routing.m_retry_failed() == 1
            rig.m_backend.m_devices = devices
            assert rig.m_routing.m_retry_failed() == 1
            assert self.c_Master(rig)[:2] == (OutputSinkState.STREAMING.value, False)
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_an_output_that_is_not_there_stays_missing(self) -> None:
        """A list that was read, also an empty one, is an answer: nothing is tried again."""
        rig = OutputRoutingRig()
        try:
            rig.m_backend.m_devices = []
            assert rig.m_discovery.m_restart_backend_and_scan().m_is_ok()
            assert rig.m_devices.m_get_devices({}, {}).m_is_ok()
            routed = rig.m_put({SettingsJsonKeys.MASTER_OUTPUT_DEVICE: CABLE})
            assert routed[OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS] == []
            assert OutputRoutingConstants.KEY_DEVICE_PROBLEM not in routed
            assert self.c_Master(rig)[:2] == (OutputSinkState.MISSING.value, False)
            assert rig.m_routing.m_retry_failed() == 0
        except Exception:
            raise
        finally:
            rig.m_close()
