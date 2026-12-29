"""The threads for the sound that the start of the app has to bring up."""

import time
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

import pytest

from src.app.denoise_status_publisher import DenoiseStatusPublisher
from src.app.device_routing_parts import device_routing_parts
from src.audio import InputReconnectPass, ReconnectSupervisor
from src.config import SettingsJsonKeys
from src.dsp_core import DenoiseStatusKeys, NodeIds
from src.dsp_nodes.denoise import DenoiseTelemetryKeys
from tests.support.launcher_rig import LauncherRig


class TestBackgroundParts:
    """The app starts without them too; only what they do shows that they run."""

    SHORT_S: float = 0.01
    SPEAKERS: str = "Scarlett 2i2 Duplex"

    @pytest.fixture(autouse=True)
    def m_build(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[bool]:
        """One started app with short waits per test."""
        try:
            monkeypatch.setattr(DenoiseStatusPublisher, "INTERVAL_S", self.SHORT_S)
            monkeypatch.setattr(
                device_routing_parts,
                "ReconnectSupervisor",
                partial(ReconnectSupervisor, base_interval_s=self.SHORT_S),
            )
            # its device refresh would open the outputs again as well
            monkeypatch.setattr(InputReconnectPass, "m_run", lambda _pass: 0)
            self.m_rig: LauncherRig = LauncherRig(tmp_path, monkeypatch)
            try:
                assert self.m_rig.m_launcher.m_start().m_is_ok()
                yield True
            finally:
                self.m_rig.m_launcher.m_stop()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitFor(condition: Callable[[], bool]) -> bool:
        """Poll until the condition holds; False only after a very generous deadline."""
        try:
            deadline = time.monotonic() + LauncherRig.WAIT_S
            while not condition() and time.monotonic() < deadline:
                time.sleep(TestBackgroundParts.SHORT_S)
            return condition()
        except Exception:
            raise
        finally:
            pass

    def test_the_figures_of_the_noise_removal_are_published(self) -> None:
        """Without the thread they stay empty in the page."""
        try:
            node = self.m_rig.m_launcher.m_get_graph().m_get_node(NodeIds.DENOISE).m_get_data()
            assert node is not None
            telemetry = node.m_get_telemetry()
            figures = [
                f"{DenoiseTelemetryKeys.PREFIX}{key}"
                for key in (DenoiseStatusKeys.ENGINE, DenoiseStatusKeys.INFER_MS)
            ]
            assert self.c_WaitFor(
                lambda: all(key in telemetry.m_to_dict()["custom_metrics"] for key in figures)
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_lost_output_comes_back(self) -> None:
        """The driver ends the stream, for example because the device was unplugged."""
        try:
            streams = self.m_rig.m_streams
            self.m_rig.m_request(
                "PUT",
                "/api/output-routing",
                {SettingsJsonKeys.MASTER_OUTPUT_DEVICE: self.SPEAKERS},
            )
            lost = streams.m_last_output_stream
            assert lost is not None and lost.m_is_active()
            lost.m_stop()
            assert self.c_WaitFor(lambda: streams.m_last_output_stream is not lost)
            again = streams.m_last_output_stream
            assert again is not None and self.c_WaitFor(again.m_is_active)
            assert lost.m_closed
        except Exception:
            raise
        finally:
            pass
