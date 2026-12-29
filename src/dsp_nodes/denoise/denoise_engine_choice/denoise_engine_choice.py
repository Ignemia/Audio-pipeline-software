"""One model on one device."""

from src.dsp_inference import InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseEngineChoice:
    """What the factory proposes and the loader starts."""

    def __init__(self, engine_id: DenoiseEngineId, device: InferenceDeviceInfo) -> None:
        """Pair a model with where it runs."""
        try:
            self.m_engine_id: DenoiseEngineId = engine_id
            self.m_device: InferenceDeviceInfo = device
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineChoice") from exc
        finally:
            pass

    @staticmethod
    def s_Name(engine: str) -> str:
        """Return the name people know a model by."""
        try:
            return DenoiseConstants.ENGINE_NAMES.get(engine, engine)
        except Exception:
            return engine
        finally:
            pass

    def m_is_same(self, other: "DenoiseEngineChoice | None") -> bool:
        """Return True for the same model on the same device."""
        try:
            if other is None:
                return False
            mine = (self.m_engine_id, self.m_device.m_key)
            return mine == (other.m_engine_id, other.m_device.m_key)
        except Exception:
            return False
        finally:
            pass

    def m_describe(self) -> str:
        """Return a sentence part such as "DPDFNet-8 on the processor"."""
        try:
            on_processor = self.m_device.m_kind == InferenceDevice.CPU
            place = DenoiseConstants.NAME_THE_PROCESSOR if on_processor else self.m_device.m_name
            return f"{DenoiseEngineChoice.s_Name(self.m_engine_id.value)} on {place}"
        except Exception:
            return ""
        finally:
            pass
