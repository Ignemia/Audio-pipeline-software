"""DenoiseEngineFactory stand-in: hands out one scripted engine and records the requests."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise import (
    DenoiseEngine,
    DenoiseEngineChoice,
    DenoiseEngineId,
    DenoiseSpeedCheck,
    IDenoiseEngineFactory,
)
from tests.support.fake_denoise_engine import FakeDenoiseEngine


class FakeDenoiseEngineFactory(IDenoiseEngineFactory):
    """Same methods as DenoiseEngineFactory; engine None = nothing installed."""

    PROCESSOR: InferenceDeviceInfo = InferenceDeviceInfo(InferenceDevice.CPU, "cpu", "Processor")
    GAME_CARD: InferenceDeviceInfo = InferenceDeviceInfo(
        InferenceDevice.DIRECTML, "gpu-game", "Game card", is_game_card=True
    )

    def __init__(
        self,
        engine: FakeDenoiseEngine | None,
        automatic: DenoiseEngineId = DenoiseEngineId.DPDFNET_8,
        place: InferenceDeviceInfo = PROCESSOR,
    ) -> None:
        """Keep the engine, what Automatic resolves to, and where it runs."""
        try:
            self.m_engine: FakeDenoiseEngine | None = engine
            self.m_automatic: DenoiseEngineId = automatic
            self.m_place: InferenceDeviceInfo = place
            self.m_planned: list[str] = []
            self.m_created: list[DenoiseEngineId] = []
            self.m_places: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_plan(self, model: str, device: str) -> ServiceResult[tuple[DenoiseEngineChoice, ...]]:
        """Resolve "auto" to the scripted engine and place."""
        try:
            self.m_planned.append(f"{model}@{device}")
            if self.m_engine is None:
                return ServiceResult.s_Err("no model installed", StatusCode.ERROR)
            engine = self.m_automatic if model == "auto" else DenoiseEngineId(model)
            places = {"auto": self.m_place, "cpu": self.PROCESSOR}
            other = InferenceDeviceInfo(InferenceDevice.DIRECTML, device, device)
            return ServiceResult.s_Ok((DenoiseEngineChoice(engine, places.get(device, other)),))
        except Exception:
            raise
        finally:
            pass

    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Hand out the scripted engine."""
        try:
            self.m_created.append(choice.m_engine_id)
            self.m_places.append(choice.m_device.m_key)
            if self.m_engine is None:
                return ServiceResult.s_Err("no model installed", StatusCode.ERROR)
            return ServiceResult.s_Ok(self.m_engine, "")
        except Exception:
            raise
        finally:
            pass

    def m_create_speed_check(self) -> DenoiseSpeedCheck:
        """Return a timer that does not wait."""
        try:
            return DenoiseSpeedCheck(is_paced=False)
        except Exception:
            raise
        finally:
            pass
