"""Inworld in the node: a crash restarts the same model; other PCs never get it offered."""

from src.dsp_inference import GpuAdapterInfo, GpuVendor
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseHealth
from tests.support.denoise_harness import DenoiseHarness as H
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe
from tests.support.stub_model_asset_locator import StubModelAssetLocator
from tests.support.virtual_clock import VirtualClock


class TestInworldInNode:
    """Scripted engines and adapters."""

    def test_child_crash_restarts_same_model(self) -> None:
        """Three restarts per minute, then a fault; a minute later it may try again."""
        try:
            clock = VirtualClock()
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine, DenoiseEngineId.INWORLD)
            worker = H.s_Class("DenoiseInferenceWorker")(factory, clock=clock.m_now)
            assert worker.m_configure(H.RATE, DenoiseEngineId.INWORLD, 0).m_is_ok()
            hop = H.s_Tone(0.01)
            for crash in range(1, 4):
                clock.m_set(float(crash))
                engine.m_alive = False
                worker.m_step_sync(hop, hop.size)
                worker.m_step_sync(hop, hop.size)
                assert engine.m_alive and engine.m_starts == 1 + crash
            assert worker.m_get_health() == DenoiseHealth.RUNNING
            clock.m_set(4.0)
            engine.m_alive = False
            for _ in range(20):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 4 and worker.m_get_health() == DenoiseHealth.FAULT
            clock.m_set(70.0)
            for _ in range(2):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 5 and worker.m_get_health() == DenoiseHealth.RUNNING
            assert factory.m_created == [DenoiseEngineId.INWORLD]
        except Exception:
            raise
        finally:
            pass

    def test_not_offered_on_amd_or_without_runtime(self) -> None:
        """AMD, or NVIDIA without the runtime, runs DPDFNet-8 and says why."""
        try:
            factory_class = H.s_Class("DenoiseEngineFactory")
            models = StubModelAssetLocator(("dpdfnet8", "dpdfnet2"))
            nvidia = GpuAdapterInfo(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            amd = GpuAdapterInfo(0, "AMD Radeon RX 9070 XT", GpuVendor.AMD, 16000)
            for adapter, installed, expected in (
                (nvidia, True, DenoiseEngineId.INWORLD),
                (nvidia, False, DenoiseEngineId.DPDFNET_8),
                (amd, True, DenoiseEngineId.DPDFNET_8),
            ):
                reason = "" if installed else "Inworld is not installed"
                state: dict[str, object] = {"installed": installed, "reason": reason}
                factory = factory_class(StubGpuAdapterProbe((adapter,)), models, lambda s=state: s)
                assert factory.m_select("auto", "auto").m_get_data() == expected
                chosen = factory.m_select("inworld", "auto")
                assert chosen.m_get_data() == expected
                assert bool(chosen.m_get_message()) == (expected != DenoiseEngineId.INWORLD)
                if reason:
                    assert reason in chosen.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_chosen_card_decides(self) -> None:
        """Picking the second card by hand uses that card's tier and index."""
        try:
            cards = (
                GpuAdapterInfo(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000),
                GpuAdapterInfo(1, "AMD Radeon RX 6400", GpuVendor.AMD, 4000),
            )
            factory = H.s_Class("DenoiseEngineFactory")(
                StubGpuAdapterProbe(cards),
                StubModelAssetLocator(("dpdfnet8", "dpdfnet2")),
                lambda: {"installed": False, "reason": "not installed"},
            )
            assert factory.m_select("auto", "1").m_get_data() == DenoiseEngineId.DPDFNET_2
            assert (
                factory.m_get_adapter_index("1") == 1 and factory.m_get_adapter_index("auto") == 0
            )
        except Exception:
            raise
        finally:
            pass

    def test_only_dpdfnet8_asks_for_headroom(self) -> None:
        """One DPDFNet-8 hop fills most of its 10 ms on the card; DPDFNet-2 does not."""
        try:
            card = GpuAdapterInfo(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            factory = H.s_Class("DenoiseEngineFactory")(
                StubGpuAdapterProbe((card,)),
                StubModelAssetLocator(("dpdfnet8", "dpdfnet2")),
                lambda: {"installed": False},
            )
            found = [
                factory.m_create(engine_id, 0).m_get_data().m_get_headroom_samples()
                for engine_id in (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_2)
            ]
            assert found == [480, 0]
        except Exception:
            raise
        finally:
            pass

    def test_missing_model_is_an_error_never_a_download(self) -> None:
        """Nothing installed: the reason comes back and no engine is built."""
        try:
            card = GpuAdapterInfo(0, "NVIDIA GeForce RTX 5070", GpuVendor.NVIDIA, 12000)
            factory = H.s_Class("DenoiseEngineFactory")(
                StubGpuAdapterProbe((card,)),
                StubModelAssetLocator(()),
                lambda: {"installed": False},
            )
            assert factory.m_select("auto", "auto").m_is_err()
            created = factory.m_create(DenoiseEngineId.DPDFNET_8, 0)
            assert created.m_is_err() and created.m_get_message()
        except Exception:
            raise
        finally:
            pass
