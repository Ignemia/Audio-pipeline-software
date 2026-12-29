"""One thing in this computer that can run a model."""

from src.dsp_inference.enums import GpuVendor, InferenceDevice, InferenceDeviceKey
from src.dsp_inference.gpu_adapter_info import GpuAdapterInfo
from src.dsp_inference.inference_constants import InferenceConstants


class InferenceDeviceInfo:
    """What the user picks from; the key stays the same when another card is added."""

    def __init__(
        self,
        kind: InferenceDevice,
        key: str,
        name: str,
        vendor: GpuVendor = GpuVendor.OTHER,
        memory_mb: int = 0,
        index: int = 0,
        is_game_card: bool = False,
        cuda_index: int = InferenceConstants.CUDA_INDEX_UNKNOWN,
    ) -> None:
        """index is DirectML's number, cuda_index NVIDIA's (-1 unknown)."""
        try:
            self.m_kind: InferenceDevice = kind
            self.m_key: str = key
            self.m_name: str = name
            self.m_vendor: GpuVendor = vendor
            self.m_memory_mb: int = memory_mb
            self.m_index: int = index
            self.m_is_game_card: bool = is_game_card
            self.m_cuda_index: int = cuda_index
        except Exception as exc:
            raise RuntimeError("Failed to initialize InferenceDeviceInfo") from exc
        finally:
            pass

    @staticmethod
    def s_Processor() -> "InferenceDeviceInfo":
        """Return the processor, which every computer has."""
        try:
            return InferenceDeviceInfo(
                InferenceDevice.CPU, InferenceDeviceKey.CPU.value, InferenceConstants.NAME_PROCESSOR
            )
        except Exception as exc:
            raise RuntimeError("Failed to describe the processor") from exc
        finally:
            pass

    def m_is_graphics(self) -> bool:
        """Return True for a graphics card, built-in graphics included."""
        try:
            return self.m_kind in (InferenceDevice.DIRECTML, InferenceDevice.APPLE_GPU)
        except Exception:
            return False
        finally:
            pass

    def m_is_separate_card(self) -> bool:
        """Return True for a separate graphics card, False for built-in graphics."""
        try:
            return self.m_is_graphics() and GpuAdapterInfo.s_IsSeparateMemory(self.m_memory_mb)
        except Exception:
            return False
        finally:
            pass

    def m_is_untried(self) -> bool:
        """Return True while nobody has run a model on such a device with this app."""
        try:
            return self.m_kind in (InferenceDevice.NPU, InferenceDevice.APPLE_GPU)
        except Exception:
            return False
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """API form."""
        try:
            return {
                "key": self.m_key,
                "kind": self.m_kind.value,
                "name": self.m_name,
                "memory_mb": self.m_memory_mb,
                "used_by_games": self.m_is_game_card,
                "untried": self.m_is_untried(),
            }
        except Exception:
            return {}
        finally:
            pass
