"""The processor, graphics cards and NPU of this computer under names that do not change."""

import platform
import sys

from src.dsp_core import DspLog
from src.dsp_inference.enums import GpuVendor, InferenceDevice, InferenceDeviceKey
from src.dsp_inference.gpu_adapter_info import GpuAdapterInfo
from src.dsp_inference.gpu_adapter_probe import GpuAdapterProbe
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inference_device_info import InferenceDeviceInfo
from src.dsp_inference.npu_probe import NpuProbe


class InferenceDeviceCatalog:
    """Every call looks again, so a card that was added or removed is noticed."""

    def __init__(
        self,
        adapter_probe: GpuAdapterProbe | None = None,
        npu_probe: NpuProbe | None = None,
        is_apple: bool | None = None,
    ) -> None:
        """Tests pass scripted probes; None asks the real computer."""
        try:
            self.__m_adapters: GpuAdapterProbe = adapter_probe or GpuAdapterProbe()
            self.__m_npu: NpuProbe = npu_probe or NpuProbe()
            self.__m_has_failed: bool = False  # the last listing of the cards broke off
            self.__m_is_apple: bool = (
                InferenceDeviceCatalog.s_IsApple() if is_apple is None else is_apple
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize InferenceDeviceCatalog") from exc
        finally:
            pass

    @staticmethod
    def s_IsApple() -> bool:
        """Return True on a Mac with an Apple chip."""
        try:
            return sys.platform == "darwin" and platform.machine() == "arm64"
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_GameCard(adapters: tuple[GpuAdapterInfo, ...]) -> GpuAdapterInfo | None:
        """Return the card games run on: the one behind the main screen, or the strongest.

        Windows lists the card behind the main screen first. On a laptop that is often the
        built-in graphics, while games run on the separate card.
        """
        try:
            playing = [card for card in adapters if not InferenceDeviceCatalog.c_IsWorkCard(card)]
            if not playing:
                return None
            first = min(playing, key=lambda card: card.m_index)
            if first.m_vram_mb >= InferenceConstants.SEPARATE_CARD_MB:
                return first
            return max(playing, key=lambda card: card.m_vram_mb)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def c_IsWorkCard(card: GpuAdapterInfo) -> bool:
        """Return True for professional cards, which are bought for work and not for games."""
        try:
            return any(
                marker.lower() in card.m_name.lower()
                for marker in InferenceConstants.WORK_CARD_NAMES
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_CudaIndex(card: GpuAdapterInfo, adapters: tuple[GpuAdapterInfo, ...]) -> int:
        """Return NVIDIA's number of a card when cards are counted in bus order; -1 unknown."""
        try:
            own = [item for item in adapters if item.m_vendor == GpuVendor.NVIDIA]
            places = sorted(item.m_bus for item in own if item.m_bus is not None)
            if card.m_bus is None or card not in own or len(places) != len(own):
                return InferenceConstants.CUDA_INDEX_UNKNOWN
            return places.index(card.m_bus)
        except Exception:
            return InferenceConstants.CUDA_INDEX_UNKNOWN
        finally:
            pass

    def __m_cards(self) -> list[InferenceDeviceInfo]:
        """Return every graphics card; equal cards are numbered in bus order."""
        try:
            self.__m_has_failed = False
            adapters = self.__m_adapters.m_list_adapters()
            game_card = InferenceDeviceCatalog.c_GameCard(adapters)
            cards: list[InferenceDeviceInfo] = []
            for card in adapters:
                equal = [item for item in adapters if item.m_model_key == card.m_model_key]
                equal.sort(key=lambda item: (item.m_bus or (0, 0, 0), item.m_index))
                name = card.m_name
                if len(equal) > 1:
                    name = f"{name} ({equal.index(card) + 1})"
                cards.append(
                    InferenceDeviceInfo(
                        InferenceDevice.DIRECTML,
                        f"{InferenceConstants.KEY_CARD_PREFIX}{card.m_model_key}-{equal.index(card)}",
                        name,
                        card.m_vendor,
                        card.m_vram_mb,
                        card.m_index,
                        card is game_card,
                        InferenceDeviceCatalog.c_CudaIndex(card, adapters),
                    )
                )
            return cards
        except Exception as exc:
            self.__m_has_failed = True
            DspLog.s_Warning(
                InferenceConstants.MSG_DEVICES_FAILED,
                InferenceConstants.LOG_COMPONENT,
                error=str(exc),
            )
            return []
        finally:
            pass

    def m_list(self) -> tuple[InferenceDeviceInfo, ...]:
        """Return the processor first, then graphics cards, then the NPU."""
        try:
            found = [InferenceDeviceInfo.s_Processor()]
            if self.__m_is_apple:
                found.append(
                    InferenceDeviceInfo(
                        InferenceDevice.APPLE_GPU,
                        InferenceDeviceKey.APPLE.value,
                        InferenceConstants.NAME_APPLE,
                    )
                )
                return tuple(found)
            found.extend(self.__m_cards())
            npu = self.__m_npu.m_find_name()
            if npu:
                found.append(
                    InferenceDeviceInfo(
                        InferenceDevice.NPU,
                        InferenceDeviceKey.NPU.value,
                        npu,
                        GpuVendor.INTEL,
                    )
                )
            return tuple(found)
        except Exception as exc:
            DspLog.s_Warning(
                InferenceConstants.MSG_DEVICES_FAILED,
                InferenceConstants.LOG_COMPONENT,
                error=str(exc),
            )
            return (InferenceDeviceInfo.s_Processor(),)
        finally:
            pass

    def m_list_graphics(self) -> tuple[InferenceDeviceInfo, ...] | None:
        """Return the graphics cards, or None when nobody could look: that is not "no card"."""
        try:
            cards = tuple(item for item in self.m_list() if item.m_is_graphics())
            if not cards and (self.__m_has_failed or self.__m_adapters.m_has_failed()):
                return None
            return cards
        except Exception as exc:
            DspLog.s_Warning(
                InferenceConstants.MSG_DEVICES_FAILED,
                InferenceConstants.LOG_COMPONENT,
                error=str(exc),
            )
            return None
        finally:
            pass

    def m_find(self, key: str) -> InferenceDeviceInfo | None:
        """Return the device behind a saved key; None when it is not in this computer.

        InferenceDeviceKey.ANY_CARD, written by the settings upgrade, stands for the strongest card.
        """
        try:
            devices = self.m_list()
            if key == InferenceDeviceKey.ANY_CARD.value:
                cards = [item for item in devices if item.m_is_graphics()]
                return max(cards, key=lambda item: item.m_memory_mb) if cards else None
            return next((item for item in devices if item.m_key == key), None)
        except Exception:
            return None
        finally:
            pass
