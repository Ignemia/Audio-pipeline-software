"""The answer of GET /api/hardware, from scripted parts to warnings."""

import math
import struct
import sys
from typing import Any

import pytest

from src.api import ApiRouter, HardwareController, HttpMethod
from src.dsp_core import ModelSpeedResult
from src.dsp_inference import GpuVendor
from src.dsp_nodes.denoise import DenoiseConstants
from src.hardware import HardwareFactReader, HardwareReportService
from src.win32 import ComputerFacts
from tests.support.stub_device_catalog import StubDeviceCatalog
from tests.support.stub_gpu_adapter_probe import StubGpuAdapterProbe


class TestHardwareReport:
    """No test asserts a value of the computer it runs on."""

    @staticmethod
    def c_Service(
        monkeypatch: pytest.MonkeyPatch,
        cores: tuple[int, ...],
        memory_mb: int,
        speeds: tuple[ModelSpeedResult, ...] = (),
        is_windows: bool = True,
    ) -> HardwareReportService:
        """Return the service of a scripted computer with an RTX 3060 that games use."""
        try:
            monkeypatch.setattr(ComputerFacts, "s_GetCoreClasses", lambda: cores)
            monkeypatch.setattr(ComputerFacts, "s_GetMemoryMb", lambda: memory_mb)
            monkeypatch.setattr(ComputerFacts, "s_GetProcessorName", lambda: "Ryzen 5 3600")
            card = StubDeviceCatalog.s_Card(0, "NVIDIA GeForce RTX 3060", GpuVendor.NVIDIA, 12288)
            reader = HardwareFactReader(StubDeviceCatalog((card,)), is_windows=is_windows)
            return HardwareReportService(reader, lambda: speeds)
        except Exception:
            raise
        finally:
            pass

    def test_the_answer_has_every_field(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The route answers "checking" at once and the parts afterwards."""
        try:
            service = self.c_Service(monkeypatch, (1, 1, 1, 1, 0, 0), 16000)
            router = ApiRouter()
            assert HardwareController(service.m_get_report).m_register_routes(router)
            route = router.m_find_route(HttpMethod.GET, "/api/hardware")
            assert route is not None and route.m_is_polled()
            assert service.m_get_report()["state"] == "checking"
            assert service.m_check()
            report: dict[str, Any] = service.m_get_report()
            assert report["state"] == "ready" and report["tier"] == "mid"
            assert "basis" not in report and "simulated" not in report
            processor = report["processor"]
            assert (processor["name"], processor["cores"]) == ("Ryzen 5 3600", 6)
            assert (processor["fast_cores"], processor["rating"]) == (4, "middle")
            card = report["graphics"][0]
            assert (card["memory_mb"], card["used_by_games"]) == (12288, True)
            assert card["name"] == "NVIDIA GeForce RTX 3060" and card["key"].startswith("gpu-")
            assert (report["graphics_rating"], report["memory_rating"]) == ("middle", "middle")
            assert (report["memory_mb"], len(report["fits"])) == (16000, 5)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("cores", "memory_mb", "expected"),
        [
            ((0,) * 8, 16000, []),
            ((0,) * 7, 16000, [("model_tight", "dpdfnet8", "guessed")]),
            (
                (0,) * 3,
                7300,
                [
                    ("model_too_slow", "dpdfnet8", "guessed"),
                    ("model_tight", "dpdfnet2", "guessed"),
                    ("low_ram", "", "measured"),
                ],
            ),
            ((), 0, []),
        ],
    )
    def test_guessed_warnings(
        self,
        monkeypatch: pytest.MonkeyPatch,
        cores: tuple[int, ...],
        memory_mb: int,
        expected: list[tuple[str, str, str]],
    ) -> None:
        """Without a measurement the fast cores count; unknown parts never warn."""
        try:
            service = self.c_Service(monkeypatch, cores, memory_mb)
            service.m_check()
            report: dict[str, Any] = service.m_get_report()
            found = [
                (item["id"], item["model"], item["basis"])
                for item in report["warnings"]
                if item["device"] in ("cpu", "")
            ]
            assert found == expected
            assert all(
                item["numbers"]["limit_ms"] == DenoiseConstants.SPEED_LIMIT_P95_MS
                for item in report["warnings"]
                if item["model"]
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("p95_ms", "fit"),
        [
            (7.0, "good"),
            (7.1, "tight"),
            (10.0, "tight"),
            (10.1, "too_slow"),
        ],
    )
    def test_a_measured_speed_beats_the_guess(
        self, monkeypatch: pytest.MonkeyPatch, p95_ms: float, fit: str
    ) -> None:
        """Three cores would be too slow; the newest measurement decides."""
        try:
            speeds = (
                ModelSpeedResult("dpdfnet8", "cpu", 1.0),
                ModelSpeedResult("dpdfnet8", "cpu", p95_ms),
            )
            service = self.c_Service(monkeypatch, (0,) * 3, 16000, speeds)
            service.m_check()
            report: dict[str, Any] = service.m_get_report()
            found = report["fits"][0]
            assert (found["model"], found["fit"], found["basis"]) == ("dpdfnet8", fit, "measured")
            assert found["p95_ms"] == p95_ms
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_speed_check_does_not_blame_the_parts(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An infinite time says that the check failed: the speed stays unknown."""
        try:
            speeds = (ModelSpeedResult("dpdfnet8", "cpu", math.inf),)
            service = self.c_Service(monkeypatch, (0,) * 3, 16000, speeds)
            service.m_check()
            report: dict[str, Any] = service.m_get_report()
            found = report["fits"][0]
            assert (found["fit"], found["basis"], found["p95_ms"]) == ("unknown", "none", None)
            warned = {(item["model"], item["device"]) for item in report["warnings"]}
            assert ("dpdfnet8", "cpu") not in warned
        except Exception:
            raise
        finally:
            pass

    def test_unknown_and_unreadable_parts(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Another system knows the threads only; a reader that fails is reported."""
        try:
            service = self.c_Service(monkeypatch, (0,) * 3, 4000, is_windows=False)
            service.m_check()
            report = service.m_get_report()
            assert (report["state"], report["tier"], report["warnings"]) == ("ready", None, [])
            assert report["graphics"] is None  # an empty list would say that there is no card
            assert report["graphics_rating"] == "unknown" and report["memory_mb"] == 0
            broken = self.c_Service(monkeypatch, (), 0)
            monkeypatch.setattr(ComputerFacts, "s_GetMemoryMb", None)
            assert broken.m_check()
            assert broken.m_get_report()["state"] == "failed"
        except Exception:
            raise
        finally:
            pass

    def test_a_ready_answer_always_has_the_parts(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The thread may finish while a request reads: READY never comes with empty parts."""
        try:
            service = self.c_Service(monkeypatch, (0,) * 4, 16000)
            stored: list[object] = [service.__dict__.pop("_HardwareReportService__m_state")]

            def read_state(owner: HardwareReportService) -> object:
                """Let the reading thread finish just before the state is read."""
                try:
                    if len(stored) == 1:
                        stored.append(stored[0])
                        owner.m_check()
                    return stored[0]
                except Exception:
                    raise
                finally:
                    pass

            # the thread may still store its state; the lambda keeps it
            state = property(read_state, lambda _, value: stored.__setitem__(0, value))
            name = "_HardwareReportService__m_state"
            monkeypatch.setattr(HardwareReportService, name, state, raising=False)
            report: dict[str, Any] = service.m_get_report()
            assert (report["state"], report["processor"]["name"]) == ("ready", "Ryzen 5 3600")
        except Exception:
            raise
        finally:
            pass

    def test_core_records_of_windows(self) -> None:
        """One record per core; a list that is cut off gives nothing instead of half the cores."""
        try:
            records = b"".join(struct.pack("=IIBB38x", 0, 48, 1, level) for level in (1, 1, 0))
            assert ComputerFacts.s_ReadCoreClasses(records) == (1, 1, 0)
            assert ComputerFacts.s_ReadCoreClasses(records[:-1]) == ()
            assert ComputerFacts.s_ReadCoreClasses(b"") == ()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
    def test_windows_answers(self) -> None:
        """The real calls work; what they say is not checked."""
        try:
            assert ComputerFacts.s_GetMemoryMb() > 0
            assert ComputerFacts.s_GetCoreClasses() and ComputerFacts.s_GetProcessorName()
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_look_at_the_cards_is_not_no_card(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nobody could look: the rating is unknown, where an empty computer is rated low."""
        try:
            monkeypatch.setattr(ComputerFacts, "s_GetCoreClasses", lambda: (0,) * 8)
            monkeypatch.setattr(ComputerFacts, "s_GetMemoryMb", lambda: 16000)
            monkeypatch.setattr(ComputerFacts, "s_GetProcessorName", lambda: "Ryzen 5 3600")
            ratings: list[object] = []
            for is_broken in (False, True):
                devices = StubDeviceCatalog(())
                monkeypatch.setattr(
                    StubGpuAdapterProbe, "m_has_failed", lambda _probe, broken=is_broken: broken
                )
                service = HardwareReportService(
                    HardwareFactReader(devices, is_windows=True), lambda: ()
                )
                assert service.m_check()
                ratings.append(service.m_get_report()["graphics_rating"])
            assert ratings == ["low", "unknown"]
        except Exception:
            raise
        finally:
            pass
