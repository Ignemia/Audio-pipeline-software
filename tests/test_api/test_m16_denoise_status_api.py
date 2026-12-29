"""GET /api/denoise/status (M16): what runs, why, and how hard it works."""

import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.api import ApiRouter, DenoiseController, HttpMethod
from src.app import DenoiseApiWiring, SpeechGateApiWiring
from src.dsp_core import DenoiseStatus, ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_inference import (
    GpuSchedulingPriority,
    GpuVendor,
    InferenceDevice,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    InworldRuntimeState,
    ModelAssetId,
    ModelAssetLocator,
    PinnedModelFetcher,
)
from src.dsp_inference.gpu_scheduling_priority.enums import GpuSchedulingLevel
from src.dsp_nodes.denoise import DenoiseHardwareAdvisor, DenoiseNode, DenoiseParamKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.fake_gpu_priority_api import FakeGpuPriorityApi
from tests.support.spy_node_command_executor import SpyNodeCommandExecutor
from tests.support.stub_device_catalog import StubDeviceCatalog
from tests.support.stub_model_asset_locator import StubModelAssetLocator


class TestDenoiseStatusApi:
    """The panel shows only what the server reports."""

    @staticmethod
    def c_Probe(name: str, vendor: GpuVendor, memory: int) -> InferenceDeviceCatalog:
        """One scripted card."""
        try:
            return StubDeviceCatalog((StubDeviceCatalog.s_Card(0, name, vendor, memory),))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Status(
        probe: InferenceDeviceCatalog, installed: bool, reason: str = ""
    ) -> dict[str, Any]:
        """Dispatch the status route for a scripted PC."""
        try:
            router = ApiRouter()
            state = InworldRuntimeState(installed, reason)
            controller = DenoiseController(
                probe,
                lambda: state,
                lambda: DenoiseApiWiring.s_GetNodeStatus(AudioGraphService()),
                StubModelAssetLocator(("dpdfnet2",)),
            )
            assert controller.m_register_routes(router)
            status, body = router.m_dispatch(HttpMethod.GET, "/api/denoise/status")
            assert status == 200
            data = body["data"]
            assert isinstance(data, dict)
            return data
        except Exception:
            raise
        finally:
            pass

    def test_devices_come_with_their_models(self) -> None:
        """DPDFNet only on the processor; Inworld only on NVIDIA; the small model first."""
        try:
            nvidia = self.c_Probe("NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            data = self.c_Status(nvidia, False, "not installed")
            processor, card = data["devices"]
            assert processor["key"] == "cpu" and processor["models"] == ["dpdfnet8", "dpdfnet2"]
            assert card["used_by_games"] is True
            assert card["models"] == ["fastenhancer_s", "fastenhancer_m", "inworld"]
            assert data["inworld"]["installed"] is False
            assert data["inworld"]["reason"] == "not installed"
            assert data["recommended_device"] == "" and data["npu"]["present"] is False
            assert data["resolved_devices"] == {"auto": "cpu", "gpu": card["key"]}
            assert [item["id"] for item in data["models"]] == [
                "dpdfnet8",
                "dpdfnet2",
                "fastenhancer_s",
                "fastenhancer_m",
            ]
            assert [item["installed"] for item in data["models"]] == [False, True, False, False]
        except Exception:
            raise
        finally:
            pass

    def test_free_card_and_npu_are_recommended(self) -> None:
        """A second card first, else a supported NPU; Automatic itself does not move there."""
        try:
            make = StubDeviceCatalog.s_Card
            first = make(0, "AMD Radeon RX 9070 XT", GpuVendor.AMD, 16000, 1)
            second = make(1, "NVIDIA GeForce RTX 3060", GpuVendor.NVIDIA, 12000, 2)
            built_in = make(1, "AMD Radeon(TM) Graphics", GpuVendor.AMD, 512, 3)
            npus = (StubDeviceCatalog.INTEL_NPU,)
            data = self.c_Status(StubDeviceCatalog((first, second), npus), True)
            assert data["recommended_device"] == data["devices"][2]["key"]
            assert data["devices"][2]["models"][0] == "inworld"
            data = self.c_Status(StubDeviceCatalog((first, built_in), npus), True)
            assert data["recommended_device"] == "npu" and data["npu"]["present"] is True
            assert data["devices"][-1]["untried"] is True
        except Exception:
            raise
        finally:
            pass

    def test_automatic_is_the_mac_graphics_only_with_inworld(self) -> None:
        """The processor elsewhere, and on a Mac until Inworld is installed."""
        try:
            devices = (
                InferenceDeviceInfo.s_Processor(),
                InferenceDeviceInfo(InferenceDevice.APPLE_GPU, "apple", "Mac graphics"),
            )
            assert DenoiseHardwareAdvisor.s_Automatic(devices, True).m_key == "apple"
            assert DenoiseHardwareAdvisor.s_Automatic(devices, False).m_key == "cpu"
        except Exception:
            raise
        finally:
            pass

    def test_stub_is_reported_honestly(self) -> None:
        """Without a denoise node the status says so and claims no noise removal."""
        try:
            data = self.c_Status(self.c_Probe("x", GpuVendor.OTHER, 8000), False)
            node = data["node"]
            assert isinstance(node, dict)
            assert node["health"] == "not_built"
            assert "not part" in str(node["message"])
        except Exception:
            raise
        finally:
            pass

    def test_a_node_status_that_raises_is_reported_as_a_fault(self) -> None:
        """The route still answers, and the node is shown with health "fault"."""
        try:

            def broken() -> DenoiseStatus:
                """A node whose status cannot be read."""
                raise RuntimeError("status failed")

            router = ApiRouter()
            probe = self.c_Probe("x", GpuVendor.OTHER, 8000)
            locator = StubModelAssetLocator(())
            controller = DenoiseController(probe, InworldRuntimeState, broken, locator)
            assert controller.m_register_routes(router)
            status, body = router.m_dispatch(HttpMethod.GET, "/api/denoise/status")
            data = body["data"]
            assert status == 200 and isinstance(data, dict)
            assert data["node"]["health"] == "fault"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PlayUntil(node: DenoiseNode, graph: AudioGraphService, health: str) -> bool:
        """Play blocks until the status route's node report shows this health, at most 20 s."""
        try:
            deadline = time.monotonic() + 20.0
            while time.monotonic() < deadline:
                node.m_process(np.zeros(DenoiseHarness.HOP, np.float32))
                if DenoiseApiWiring.s_GetNodeStatus(graph).m_health == health:
                    return True
                time.sleep(0.01)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_a_model_downloaded_later_is_loaded_when_the_download_ends(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The end of the download lets the node try again; asking for the status does not."""
        factory = FakeDenoiseEngineFactory(None)
        node = DenoiseNode(**DenoiseHarness.s_Parts(factory))
        try:
            graph = AudioGraphService()
            graph.m_register_node(node)
            assert node.m_start_async_worker().m_is_ok()
            assert self.c_PlayUntil(node, graph, "missing_model")
            assert factory.m_created == []

            factory.m_engine = FakeDenoiseEngine()
            DenoiseApiWiring.s_GetNodeStatus(graph)
            node.m_process(np.zeros(DenoiseHarness.HOP, np.float32))
            assert DenoiseApiWiring.s_GetNodeStatus(graph).m_health == "missing_model"

            monkeypatch.setattr(
                PinnedModelFetcher,
                "m_fetch",
                lambda _fetcher, _spec, folder: ServiceResult.s_Ok(str(folder)),
            )
            monkeypatch.setattr(
                ModelAssetLocator, "s_PathFor", lambda spec: str(tmp_path / spec.m_model_id)
            )
            downloads = SpeechGateApiWiring.s_BuildDownloads(
                AudioPipelineService(graph_service=graph), SpyNodeCommandExecutor()
            )
            assert downloads.m_start(ModelAssetId.DPDFNET_8.value).m_is_ok()
            assert downloads.m_join(10.0)
            assert self.c_PlayUntil(node, graph, "running")
            assert len(factory.m_created) == 1
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_live_status_from_running_node(self) -> None:
        """Engine, health, timing, late share and delay come from the node, not from guesses."""
        try:
            engine = FakeDenoiseEngine(gain=0.1)
            windows = FakeGpuPriorityApi()
            factory = FakeDenoiseEngineFactory(engine, place=FakeDenoiseEngineFactory.GAME_CARD)
            node = DenoiseHarness.s_Make(
                factory,
                params={DenoiseParamKeys.GPU_PRIORITY: "on"},
                gpu_priority=GpuSchedulingPriority(windows.m_set, windows.m_get),
            )
            router = ApiRouter()
            probe = self.c_Probe("NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            controller = DenoiseController(
                probe,
                InworldRuntimeState,
                node.m_get_denoise_status,
                StubModelAssetLocator(()),
            )
            assert controller.m_register_routes(router)
            DenoiseHarness.s_Run(node, DenoiseHarness.s_Tone(3.0), 480)
            _, body = router.m_dispatch(HttpMethod.GET, "/api/denoise/status")
            data = body["data"]
            assert isinstance(data, dict)
            live = data["node"]
            assert live["engine"] == "dpdfnet8" and live["health"] == "running"
            assert live["device"] == "gpu-game" and live["device_name"] == "Game card"
            assert live["on_game_card"] is True
            assert live["late_percent"] == 0.0 and live["infer_ms"] > 0.0
            assert live["infer_p99_ms"] >= live["infer_ms"]
            assert abs(live["latency_ms"] - node.m_get_latency_samples() / 48.0) < 0.1
            assert 15.0 < live["reduction_db"] < 25.0
            assert live["restart_required"] is False
            assert live["gpu_priority"] is True and live["gpu_priority_message"] == ""
            assert windows.m_requested == [GpuSchedulingLevel.HIGH]
            assert live["message"] == ""
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(metrics, dict)
            assert "denoise_infer_ms" not in metrics, "asking changes nothing"
        except Exception:
            raise
        finally:
            pass
