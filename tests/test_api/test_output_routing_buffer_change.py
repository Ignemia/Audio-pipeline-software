"""A new buffer size from PUT /api/global reaches the open output sinks (QUALITY-AUDIO-09)."""

from pathlib import Path

import numpy as np
import pytest

from src.api import ApiRouteConstants, ApiRouter, HttpMethod
from src.app import AppLaunchOptions, ApplicationLauncher
from src.audio import (
    DeviceDiscoveryService,
    LoopbackReferenceService,
    MasterOutputConstants,
    OutputSinkJsonKeys,
)
from src.config import SettingsJsonKeys
from tests.support.failing_command_executor import FailingCommandExecutor
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.output_routing_rig import OutputRoutingRig

RATE = 48000
PERIOD = 480
START_BLOCK = 512
CABLE_INDEX = 5
PHONES_INDEX = 3
K = MasterOutputConstants


class TestOutputRoutingBufferChange:
    """The engine and both sinks work with the same buffer size after every settings change."""

    @staticmethod
    def s_OpenRig() -> OutputRoutingRig:
        """Return a rig at START_BLOCK that streams into the cable and the headphones."""
        try:
            rig = OutputRoutingRig()
            ctrl = rig.m_build_engine_ctrl()
            assert ctrl.m_update_global({}, {SettingsJsonKeys.BUFFER_SIZE: START_BLOCK}).m_is_ok()
            rig.m_put(
                {
                    SettingsJsonKeys.MASTER_OUTPUT_DEVICE: OutputRoutingRig.CABLE,
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET: "hardware",
                    SettingsJsonKeys.MONITOR_DEVICE_NAME: OutputRoutingRig.PHONES,
                }
            )
            return rig
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AreSinksOpenAt(rig: OutputRoutingRig, block: int) -> bool:
        """Return True when both sinks stream with the fill target of block."""
        try:
            bus = rig.m_engine.m_get_output_bus()
            return bus.m_get_master().m_is_open_on(
                CABLE_INDEX, RATE, block
            ) and bus.m_get_monitor().m_is_open_on(PHONES_INDEX, RATE, block)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_CountGaps(rig: OutputRoutingRig, block: int, pushes: int) -> int:
        """Feed the cable in blocks, let it play in device periods; return the dropouts."""
        try:
            sink = rig.m_engine.m_get_output_bus().m_get_master()
            sound = np.full(block, 0.1, dtype=np.float32)
            out = np.zeros((PERIOD, 2), dtype=np.float32)
            owed = 0
            for _ in range(pushes):
                sink.m_push_block(sound)
                owed += block
                while owed >= PERIOD:
                    sink.m_audio_callback(out, PERIOD, None, None)
                    owed -= PERIOD
            return int(sink.m_get_status_dict()[OutputSinkJsonKeys.UNDERRUNS])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [256, 1024, 2048, 4096, 8192])
    def test_new_buffer_size_plays_without_gaps(self, block: int) -> None:
        """Both sinks get the fill target of the new size, and the cable never runs dry."""
        try:
            rig = self.s_OpenRig()
            try:
                assert self.s_AreSinksOpenAt(rig, START_BLOCK)
                ctrl = rig.m_build_engine_ctrl()
                assert ctrl.m_update_global({}, {SettingsJsonKeys.BUFFER_SIZE: block}).m_is_ok()
                assert rig.m_engine.m_get_config().m_get_buffer_size_samples() == block
                assert self.s_CountGaps(rig, block, 40) == 0
                assert self.s_AreSinksOpenAt(rig, block)
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_lower_buffer_size_gives_the_delay_back(self) -> None:
        """From 4096 to 256 the fill target falls to TARGET_FILL_MS instead of keeping 85 ms."""
        try:
            rig = self.s_OpenRig()
            try:
                ctrl = rig.m_build_engine_ctrl()
                for block in (4096, 256):
                    assert ctrl.m_update_global(
                        {}, {SettingsJsonKeys.BUFFER_SIZE: block}
                    ).m_is_ok()
                    assert self.s_AreSinksOpenAt(rig, block)
                assert not self.s_AreSinksOpenAt(rig, 4096)
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_same_fill_target_keeps_the_streams_open(self) -> None:
        """128 to 512 share the TARGET_FILL_MS target, so the sinks are not reopened for nothing."""
        try:
            rig = self.s_OpenRig()
            try:
                opens = len(rig.m_factory.m_output_opens)
                ctrl = rig.m_build_engine_ctrl()
                assert ctrl.m_update_global({}, {SettingsJsonKeys.BUFFER_SIZE: 128}).m_is_ok()
                assert len(rig.m_factory.m_output_opens) == opens
                assert self.s_AreSinksOpenAt(rig, 128)
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_reverted_change_takes_the_sinks_back(self) -> None:
        """When the node update fails, the engine and the sinks return to the old size."""
        try:
            rig = self.s_OpenRig()
            try:
                opens = len(rig.m_factory.m_output_opens)
                ctrl = rig.m_build_engine_ctrl(FailingCommandExecutor())
                payload: dict[str, object] = {
                    SettingsJsonKeys.BUFFER_SIZE: 4096,
                    SettingsJsonKeys.APP_MODE: "adv",
                }
                assert ctrl.m_update_global({}, payload).m_is_err()
                assert len(rig.m_factory.m_output_opens) == opens + 4  # both sinks, there and back
                assert rig.m_engine.m_get_config().m_get_buffer_size_samples() == START_BLOCK
                assert self.s_AreSinksOpenAt(rig, START_BLOCK)
            finally:
                rig.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_launcher_connects_the_engine_settings_with_the_sinks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The composed app reopens the sink too (nothing is started, all devices are mocks)."""
        routers: list[ApiRouter] = []

        def Build_Router() -> ApiRouter:
            """Build the router of the launcher and keep it for the test."""
            routers.append(ApiRouter())
            return routers[-1]

        monkeypatch.setattr(
            "src.app.core_api_wiring.core_api_wiring.ApiRouter", Build_Router
        )
        launcher = ApplicationLauncher(
            AppLaunchOptions(
                m_config_dir=tmp_path,
                m_is_no_persist=True,
            ),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
        )
        try:
            sink = launcher.m_get_audio_engine().m_get_output_bus().m_get_master()
            requests = (
                (ApiRouteConstants.ROUTE_GLOBAL, b'{"buffer_size": 512}'),
                (
                    ApiRouteConstants.ROUTE_OUTPUT_ROUTING,
                    b'{"master_output_device": "Sony INZONE H9 Headphones"}',
                ),
                (ApiRouteConstants.ROUTE_GLOBAL, b'{"buffer_size": 4096}'),
            )
            for route, body in requests:
                status, reply = routers[0].m_dispatch(HttpMethod.PUT, route, body)
                assert status == 200, reply
            assert sink.m_is_open_on(PHONES_INDEX, RATE, 4096)
        except Exception:
            raise
        finally:
            launcher.m_stop()
