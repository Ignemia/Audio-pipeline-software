"""What the real Windows says about this computer; every other test scripts these calls.

Opt-in, because no usual test reads the computer it runs on: set RA_REAL_HARDWARE=1.
"""

import os
import sys
from collections.abc import Iterator
from typing import Any

import pytest

from src.dsp_core import DspLog, DspLogSeverity
from src.dsp_inference import GpuAdapterProbe, NpuProbe
from src.win32 import ComputerFacts
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


@pytest.mark.skipif(
    not (sys.platform == "win32" and os.environ.get("RA_REAL_HARDWARE") == "1"),
    reason="needs Windows and RA_REAL_HARDWARE=1",
)
class TestRealWindowsFacts:
    """Only reads. A wrong call gives an empty answer or a warning, not an error."""

    # the real functions, taken before the tests' own answers replace them
    GET_MEMORY_MB = staticmethod(ComputerFacts.s_GetMemoryMb)
    GET_PROCESSOR_NAME = staticmethod(ComputerFacts.s_GetProcessorName)
    GET_CORE_CLASSES = staticmethod(ComputerFacts.s_GetCoreClasses)
    LIST_ADAPTERS = staticmethod(GpuAdapterProbe.m_list_adapters)
    READ_NPUS = staticmethod(NpuProbe.c_ReadRegistry)

    MIN_MEMORY_MB: int = 1024
    MAX_MEMORY_MB: int = 8 * 1024 * 1024
    DISPLAY_CLASS_KEY: str = (
        r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    )
    CARD_MAKERS: tuple[str, ...] = ("VEN_10DE", "VEN_1002", "VEN_8086")  # NVIDIA, AMD, Intel

    @pytest.fixture(autouse=True)
    def m_no_warnings(self) -> Iterator[bool]:
        """Fail when a call logged that it could not read something."""
        sink = RecordingDspLogSink()
        try:
            DspLog.s_InstallSink(sink)
            yield True
            problems = [entry for entry in sink.m_entries if entry[0] >= DspLogSeverity.WARNING]
            assert problems == []
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    @classmethod
    def c_CountRegisteredCards(cls) -> int:
        """Return how many cards of the known makers have a driver, from another source."""
        try:
            import winreg

            registry: Any = winreg
            count = 0
            with registry.OpenKey(registry.HKEY_LOCAL_MACHINE, cls.DISPLAY_CLASS_KEY) as cards:
                for index in range(registry.QueryInfoKey(cards)[0]):
                    name = registry.EnumKey(cards, index)
                    if not name.isdigit():
                        continue
                    try:
                        with registry.OpenKey(cards, name) as card:
                            hardware = str(registry.QueryValueEx(card, "MatchingDeviceId")[0])
                    except FileNotFoundError:
                        continue  # an entry without a device
                    count += any(maker in hardware.upper() for maker in cls.CARD_MAKERS)
            return count
        except Exception:
            raise
        finally:
            pass

    def test_processor_and_memory(self) -> None:
        """Python counts the threads on its own, so there cannot be more cores than that."""
        try:
            assert self.GET_PROCESSOR_NAME()
            assert 1 <= len(self.GET_CORE_CLASSES()) <= (os.cpu_count() or 0)
            assert self.MIN_MEMORY_MB <= self.GET_MEMORY_MB() <= self.MAX_MEMORY_MB
        except Exception:
            raise
        finally:
            pass

    def test_graphics_cards(self) -> None:
        """A computer with a card of a known maker lists at least one; a virtual one lists none."""
        try:
            probe = GpuAdapterProbe()
            cards = self.LIST_ADAPTERS(probe)
            assert probe.m_has_failed() is False
            assert bool(cards) or self.c_CountRegisteredCards() == 0
            for card in cards:
                assert card.m_name
                assert 0 <= card.m_vram_mb <= self.MAX_MEMORY_MB
        except Exception:
            raise
        finally:
            pass

    def test_ai_processors(self) -> None:
        """Most computers have none; the lookup itself must work."""
        try:
            assert all(name and hardware for name, hardware in self.READ_NPUS())
        except Exception:
            raise
        finally:
            pass
