"""GET /api/denoise/status (M16): what runs, why, and what is not built yet."""

from typing import Any

from src.api import ApiRouter, DenoiseController, HttpMethod
from src.dsp_inference import GpuAdapterInfo, GpuAdapterProbe, GpuVendor
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe


class TestDenoiseStatusApi:
    """The panel shows only what the server reports."""

    @staticmethod
    def c_Probe(name: str, vendor: GpuVendor, memory: int) -> GpuAdapterProbe:
        """One scripted adapter."""
        try:
            return StubGpuAdapterProbe((GpuAdapterInfo(0, name, vendor, memory),))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Status(probe: GpuAdapterProbe, installed: bool, reason: str = "") -> dict[str, Any]:
        """Dispatch the status route for a scripted PC."""
        try:
            router = ApiRouter()
            state: dict[str, object] = {"installed": installed, "reason": reason}
            assert DenoiseController(probe, lambda: state).m_register_routes(router)
            status, body = router.m_dispatch(HttpMethod.GET, "/api/denoise/status")
            assert status == 200
            data = body["data"]
            assert isinstance(data, dict)
            return data
        except Exception:
            raise
        finally:
            pass

    def test_status_reports_reason(self) -> None:
        """Inworld is recommended only on a high-end NVIDIA card with a working runtime."""
        try:
            nvidia = self.c_Probe("NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            data = self.c_Status(nvidia, True)
            assert data["tier"] == "high_nvidia" and data["recommended"][0] == "inworld"
            data = self.c_Status(nvidia, False, "not installed")
            assert data["recommended"][0] == "dpdfnet8"
            assert data["inworld"]["reason"] == "not installed"
            amd = self.c_Probe("AMD Radeon RX 9070 XT", GpuVendor.AMD, 16000)
            data = self.c_Status(amd, True)
            assert data["inworld"]["usable"] is False
            assert data["recommended"] == ["dpdfnet8", "dpdfnet2"]
            assert [m["id"] for m in data["models"]] == ["dpdfnet8", "dpdfnet2"]
        except Exception:
            raise
        finally:
            pass

    def test_stub_is_reported_honestly(self) -> None:
        """Until the node exists, the status says so and claims no noise removal."""
        try:
            data = self.c_Status(self.c_Probe("x", GpuVendor.OTHER, 8000), False)
            node = data["node"]
            assert isinstance(node, dict)
            assert node["health"] == "not_built"
            assert "not built" in str(node["message"])
        except Exception:
            raise
        finally:
            pass

    def test_live_status_from_running_node(self) -> None:
        """Engine, health, timing, late share and delay come from the node, not from guesses."""
        try:
            engine = FakeDenoiseEngine(gain=0.1)
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
            router = ApiRouter()
            probe = self.c_Probe("NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            controller = DenoiseController(probe, lambda: {}, node.m_get_denoise_status)
            assert controller.m_register_routes(router)
            DenoiseHarness.s_Run(node, DenoiseHarness.s_Tone(3.0), 480)
            _, body = router.m_dispatch(HttpMethod.GET, "/api/denoise/status")
            data = body["data"]
            assert isinstance(data, dict)
            live = data["node"]
            assert live["engine"] == "dpdfnet8" and live["health"] == "running"
            assert live["late_percent"] == 0.0 and live["infer_ms"] >= 0.0
            assert live["infer_p99_ms"] >= live["infer_ms"]
            assert abs(live["latency_ms"] - node.m_get_latency_samples() / 48.0) < 0.1
            assert 15.0 < live["reduction_db"] < 25.0
            assert live["restart_required"] is False and live["gpu_priority"] in (True, False)
            assert "message" in live
        except Exception:
            raise
        finally:
            pass
