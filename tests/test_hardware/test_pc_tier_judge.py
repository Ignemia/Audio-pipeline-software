"""The class of each part and the tier of the whole computer."""

import pytest

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceInfo
from src.hardware import HardwareTier, ModelFit, PartRating, PcTierJudge

LOW, MIDDLE, HIGH = PartRating.LOW, PartRating.MIDDLE, PartRating.HIGH


class TestPcTierJudge:
    """Both sides of the maintainer's limits, laptop parts and names nobody can read."""

    @pytest.mark.parametrize(
        ("name", "rating"),
        [
            ("AMD Ryzen 5 2600 Six-Core Processor", LOW),
            ("AMD Ryzen 5 3600 6-Core Processor", MIDDLE),
            ("AMD Ryzen 7 7700X 8-Core Processor", MIDDLE),
            ("AMD Ryzen 7 7800X3D 8-Core Processor", HIGH),
            ("AMD Ryzen 9 5950X 16-Core Processor", MIDDLE),
            ("AMD Ryzen 9 7900X 12-Core Processor", HIGH),
            ("AMD Ryzen 9 9900X 12-Core Processor", HIGH),
            ("AMD Ryzen 7 8700G w/ Radeon 780M Graphics", MIDDLE),
            ("AMD Ryzen 9 7940HS w/ Radeon 780M Graphics", MIDDLE),
            ("AMD Ryzen 9 7945HX with Radeon Graphics", HIGH),
            ("AMD Ryzen 5 5500U with Radeon Graphics", LOW),
            ("AMD Ryzen 5 5600H with Radeon Graphics", MIDDLE),
            ("AMD Ryzen AI 9 HX 370 w/ Radeon 890M", MIDDLE),
            ("Intel(R) Core(TM) i7-7700K CPU @ 4.20GHz", LOW),
            ("Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz", MIDDLE),
            ("12th Gen Intel(R) Core(TM) i7-12700K", HIGH),
            ("12th Gen Intel(R) Core(TM) i7-12700H", MIDDLE),
            ("12th Gen Intel(R) Core(TM) i5-12600K", MIDDLE),
            ("13th Gen Intel(R) Core(TM) i5-13600K", HIGH),
            ("13th Gen Intel(R) Core(TM) i5-13400F", MIDDLE),
            ("Intel(R) Core(TM) i5-14400F", MIDDLE),
            ("Intel(R) Core(TM) i5-14500", MIDDLE),
            ("Intel(R) Core(TM) i5-14600K", HIGH),
            ("11th Gen Intel(R) Core(TM) i7-1165G7 @ 2.80GHz", LOW),
            ("Intel(R) Core(TM) i7-10750H CPU @ 2.60GHz", LOW),
            ("13th Gen Intel(R) Core(TM) i9-13900HX", HIGH),
            ("Intel(R) Core(TM) Ultra 7 265K", HIGH),
            ("Intel(R) Core(TM) Ultra 7 155H", MIDDLE),
            ("Intel(R) N100", LOW),
        ],
    )
    def test_processor_names(self, name: str, rating: PartRating) -> None:
        """A readable name decides, whatever was measured."""
        try:
            assert PcTierJudge.s_RateProcessor(name, ModelFit.UNKNOWN) == rating
            assert PcTierJudge.s_RateProcessor(name, ModelFit.TOO_SLOW) == rating
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("fit", "rating"),
        [
            (ModelFit.GOOD, HIGH),
            (ModelFit.TIGHT, MIDDLE),
            (ModelFit.TOO_SLOW, LOW),
            (ModelFit.UNKNOWN, PartRating.UNKNOWN),
        ],
    )
    def test_an_unreadable_processor_counts_by_its_speed(
        self, fit: ModelFit, rating: PartRating
    ) -> None:
        """Without a measurement it stays unknown."""
        try:
            assert PcTierJudge.s_RateProcessor("Virtual CPU", fit) == rating
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("name", "memory_mb", "rating"),
        [
            ("NVIDIA GeForce RTX 2060", 6144, LOW),
            ("NVIDIA GeForce RTX 2060 SUPER", 8192, MIDDLE),
            ("NVIDIA GeForce GTX 1080 Ti", 11264, LOW),
            ("NVIDIA GeForce RTX 4070 SUPER", 11994, MIDDLE),
            ("NVIDIA GeForce RTX 4070 Ti", 11994, HIGH),
            ("NVIDIA GeForce RTX 4070 Ti SUPER", 16376, HIGH),
            ("NVIDIA GeForce RTX 4080", 16376, HIGH),
            ("NVIDIA GeForce RTX 4080", 11264, MIDDLE),
            ("NVIDIA GeForce RTX 4080 Laptop GPU", 12282, MIDDLE),
            ("NVIDIA GeForce RTX 5070 Ti", 16303, HIGH),
            ("NVIDIA GeForce RTX 5070", 12227, MIDDLE),
            ("NVIDIA GeForce RTX 6080", 16384, HIGH),
            ("NVIDIA RTX 6000 Ada Generation", 49140, HIGH),
            ("NVIDIA RTX 5000 Ada Generation Laptop GPU", 16376, HIGH),
            ("NVIDIA RTX 4000 Ada Generation Laptop GPU", 12282, MIDDLE),
            ("NVIDIA RTX 2000 Ada Generation", 16380, MIDDLE),
            ("NVIDIA GeForce RTX 3050 Laptop GPU", 4096, LOW),
            ("AMD Radeon RX 7900 XT", 20464, MIDDLE),
            ("AMD Radeon RX 7900 XTX", 24560, HIGH),
            ("AMD Radeon RX 580 Series", 8192, LOW),
            ("Intel(R) Arc(TM) B580 Graphics", 12216, MIDDLE),
            ("AMD Radeon(TM) Graphics", 2021, LOW),
            ("Some card", 24576, MIDDLE),
            ("Some card", 4096, LOW),
        ],
    )
    def test_graphics_cards(self, name: str, memory_mb: int, rating: PartRating) -> None:
        """Ranked by AI inference; the memory can only lower the class."""
        try:
            card = InferenceDeviceInfo(
                InferenceDevice.DIRECTML, "gpu-1", name, GpuVendor.OTHER, memory_mb
            )
            built_in = InferenceDeviceInfo(InferenceDevice.DIRECTML, "gpu-2", "Built in")
            assert PcTierJudge.s_RateGraphics((built_in, card)) == rating
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("memory_mb", "rating"),
        [
            (0, PartRating.UNKNOWN),
            (8192, LOW),
            (8193, MIDDLE),
            (29491, MIDDLE),
            (29492, HIGH),
            (95924, HIGH),
        ],
    )
    def test_memory(self, memory_mb: int, rating: PartRating) -> None:
        """8 GB is low; a computer sold with 32 GB is high though the system keeps a part."""
        try:
            assert PcTierJudge.s_RateMemory(memory_mb) == rating
        except Exception:
            raise
        finally:
            pass

    def test_the_tier_needs_all_three_parts(self) -> None:
        """No card at all is low; a part that nobody could read makes the middle."""
        try:
            assert PcTierJudge.s_RateGraphics(()) == LOW
            assert PcTierJudge.s_RateGraphics(None) == PartRating.UNKNOWN
            assert PcTierJudge.s_Judge(LOW, LOW, LOW) == HardwareTier.BUDGET
            assert PcTierJudge.s_Judge(HIGH, HIGH, HIGH) == HardwareTier.HIGH
            assert PcTierJudge.s_Judge(HIGH, LOW, HIGH) == HardwareTier.MID
            assert PcTierJudge.s_Judge(LOW, PartRating.UNKNOWN, LOW) == HardwareTier.MID
            assert PcTierJudge.s_Judge(*(PartRating.UNKNOWN,) * 3) is None
        except Exception:
            raise
        finally:
            pass
