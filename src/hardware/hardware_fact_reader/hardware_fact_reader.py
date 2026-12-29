"""Reads the parts of this computer."""

import os
import sys

from src.dsp_inference import InferenceDeviceCatalog
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.processor_facts import ProcessorFacts
from src.win32 import ComputerFacts


class HardwareFactReader:
    """Under Windows everything; other systems tell only the number of threads so far.

    The cards come from the list that AI Denoise uses, so their keys are the same.
    """

    def __init__(
        self,
        devices: InferenceDeviceCatalog | None = None,
        computer: type[ComputerFacts] = ComputerFacts,
        is_windows: bool = sys.platform == "win32",
    ) -> None:
        """Tests pass a scripted list and scripted Windows calls."""
        try:
            self.__m_devices: InferenceDeviceCatalog = devices or InferenceDeviceCatalog()
            self.__m_computer: type[ComputerFacts] = computer
            self.__m_is_windows: bool = is_windows
        except Exception as exc:
            raise RuntimeError("Failed to initialize HardwareFactReader") from exc
        finally:
            pass

    def m_read(self) -> HardwareFacts:
        """Return the parts; one that cannot be read is unknown, and the others stay."""
        try:
            threads = os.cpu_count() or 0
            if not self.__m_is_windows:
                return HardwareFacts(ProcessorFacts(m_threads=threads))
            classes = self.__m_computer.s_GetCoreClasses()
            fast_cores = classes.count(max(classes)) if classes else 0
            name = self.__m_computer.s_GetProcessorName()
            cards = tuple(card for card in self.__m_devices.m_list() if card.m_is_graphics())
            return HardwareFacts(
                ProcessorFacts(name, len(classes), fast_cores, threads),
                cards,
                self.__m_computer.s_GetMemoryMb(),
            )
        except Exception as exc:
            raise RuntimeError("Asking about processor, graphics cards or memory failed") from exc
        finally:
            pass
