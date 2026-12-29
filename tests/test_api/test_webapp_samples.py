"""The answers the webapp tests are given are the ones the real server gives."""

import json
import re
from collections.abc import Iterator
from typing import Any

import pytest

from src.api import ApiRouter, DenoiseController, HttpMethod
from src.app.denoise_api_wiring import DenoiseApiWiring
from src.config import SettingsSchemaConstants
from src.dsp_core import ModelSpeedResult
from src.dsp_graph import AudioGraphService
from src.dsp_inference import GpuVendor, InworldRuntimeState
from src.hardware import HardwareFactReader, HardwareReportService
from src.win32 import ComputerFacts
from tests.support.api_harness import ApiHarness
from tests.support.gui_contract_constants import GuiContractConstants
from tests.support.live_topology_payloads import LiveTopologyPayloads
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.stub_device_catalog import StubDeviceCatalog
from tests.support.stub_model_asset_locator import StubModelAssetLocator

SAMPLES: dict[str, dict[str, Any]] = json.loads(
    GuiContractConstants.API_SAMPLES_FILE.read_text(encoding="utf-8")
)
# The API harness leaves this route out: it looks for the real graphics card.
DENOISE_STATUS = "GET /api/denoise/status"
# It rates the real computer, so a test of its own scripts the parts.
HARDWARE = "GET /api/hardware"
IMPORT = "POST /api/settings/import"
CREATE_PRESET = "POST /api/eq/presets"
CHANGES_OF_PRESET = ("PUT /api/eq/presets/{mine}", "DELETE /api/eq/presets/{mine}")
DELETE_TAKE = "DELETE /api/recordings/{rec_1}"
# The server imports only a document of the current kind with something to take over.
IMPORT_BODY = {
    "document_kind": "simplyvoice-settings",
    "schema_version": SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
    "nodes": {"gate": {"params": {"thresh": -48.0}}},
}


@pytest.fixture(scope="module")
def Sample_Server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[ApiHarness]:
    """One server for all samples; its settings and takes are temporary."""
    folder = tmp_path_factory.mktemp("samples")
    backend = MockAudioBackendProvider()
    # a virtual cable, so that the list of virtual outputs has an entry
    cable = dict(backend.m_devices[3], name="CABLE Input (VB-Audio Virtual Cable)")
    backend.m_devices = [*backend.m_devices, cable]
    harness = ApiHarness(folder / "settings", folder / "takes", backend=backend)
    try:
        yield harness
    except Exception:
        raise
    finally:
        harness.m_shutdown()


class TestWebappSamples:
    """frontend/webapp/tests/apiSamples.json against the server; appHarness.ts uses the file."""

    @staticmethod
    def c_Differences(sample: object, real: object, place: str) -> list[str]:
        """Every field of the sample that the real answer lacks or that has another type there."""
        try:
            if sample is None or real is None:
                return []
            if isinstance(sample, dict):
                if not isinstance(real, dict):
                    return [f"{place} is no object"]
                found = [f"{place}.{key} is missing" for key in sample if key not in real]
                for key in sample.keys() & real.keys():
                    found += TestWebappSamples.c_Differences(
                        sample[key], real[key], f"{place}.{key}"
                    )
                return found
            if isinstance(sample, list):
                if not isinstance(real, list):
                    return [f"{place} is no list"]
                if not sample:
                    return []
                if not real:
                    return [f"{place} is empty, so the fields of its entries are not compared"]
                return TestWebappSamples.c_Differences(sample[0], real[0], f"{place}[0]")
            is_number = all(
                isinstance(value, (int, float)) and not isinstance(value, bool)
                for value in (sample, real)
            )
            return [] if is_number or type(sample) is type(real) else [f"{place} has another type"]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Send(server: ApiHarness, key: str, body: object) -> tuple[int, dict[str, Any]]:
        """Send the request of a sample; {gate} in its path is gate, {mine} a new entry."""
        try:
            method, path = key.split(" ", 1)
            if key == DELETE_TAKE:  # one has to be there
                server.m_request_json("POST", "/api/recordings/start", {})
                taken = server.m_request_json("POST", "/api/recordings/stop", {})[1]["data"]
                path = path.replace("{rec_1}", taken["recording_id"])
            if key in CHANGES_OF_PRESET:  # and an own preset
                title = {"title": f"For {method}"}
                made = server.m_request_json(
                    "POST", "/api/eq/presets", {**SAMPLES[CREATE_PRESET]["body"], **title}
                )
                path = path.replace("{mine}", made[1]["data"]["saved_id"])
            if key == "GET /api/recordings":  # a list of takes needs one
                server.m_request_json("POST", "/api/recordings/start", {})
                server.m_request_json("POST", "/api/recordings/stop", {})
            if key == "GET /api/eq/presets":  # and the user's own presets too
                preset = {"title": "Warm", "curve": SAMPLES[key]["data"]["own"][0]["curve"]}
                assert server.m_request_json("POST", path, preset)[0] == 200
            if key == "POST /api/recordings/stop":
                server.m_request_json("POST", "/api/recordings/start", {})
            if key == "POST /api/nodes/gate/calibrate":
                chain = LiveTopologyPayloads.c_GateChain()
                assert server.m_request_json("POST", "/api/graph/edges", chain)[0] == 200
                assert server.m_engine.m_start().m_is_ok()
            if key == "POST /api/models/{silero}/cancel":  # one has to run
                server.m_model_gate.clear()
                server.m_request_json("POST", "/api/models/silero/download", {})
            return server.m_request_json(method, re.sub(r"[{}]", "", path), body)
        except Exception:
            raise
        finally:
            server.m_model_gate.set()

    @pytest.mark.parametrize(
        "key", [key for key in SAMPLES if key not in (DENOISE_STATUS, HARDWARE)]
    )
    def test_the_server_takes_the_request_and_answers_like_the_sample(
        self, Sample_Server: ApiHarness, key: str
    ) -> None:
        """The sample request is accepted and each field of the sample answer really comes."""
        try:
            sample = SAMPLES[key]
            body = IMPORT_BODY if key == IMPORT else sample.get("body")
            status, answer = self.c_Send(Sample_Server, key, body)
            assert status == 200, answer
            assert answer["success"] is True
            assert self.c_Differences(sample["data"], answer["data"], "data") == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("key", "field"),
        [(key, field) for key, sample in SAMPLES.items() for field in sample.get("needs", [])],
    )
    def test_the_server_refuses_a_request_without_a_needed_field(
        self, Sample_Server: ApiHarness, key: str, field: str
    ) -> None:
        """What the webapp tests insist on is what the server insists on, with a reason."""
        try:
            body = {name: value for name, value in SAMPLES[key]["body"].items() if name != field}
            status, answer = self.c_Send(Sample_Server, key, body)
            assert status == 400
            assert answer["success"] is False and answer["message"]
        except Exception:
            raise
        finally:
            pass

    def test_the_server_keeps_the_values_of_the_sample_settings(
        self, Sample_Server: ApiHarness
    ) -> None:
        """No value is refused or replaced; the graph is the server's own (no ANC pair here)."""
        try:
            state = self.c_Send(Sample_Server, "GET /api/state", None)[1]
            graph = state["data"]["settings"]["graph"]
            document = {**SAMPLES["GET /api/state"]["data"]["settings"], "graph": graph}
            # the equalizer names an own preset, which has to exist: a missing one becomes Custom
            preset = {**SAMPLES[CREATE_PRESET]["body"], "title": "For the sample settings"}
            created, made = self.c_Send(Sample_Server, CREATE_PRESET, preset)
            assert created == 200, made
            own_preset = f"own:{made['data']['saved_id']}"
            equalizer = {**document["nodes"]["eq"], "active_preset": own_preset}
            document["nodes"] = {**document["nodes"], "eq": equalizer}
            status, answer = self.c_Send(
                Sample_Server, "PUT /api/settings", {"settings": document}
            )
            assert status == 200, answer
            kept = answer["data"]["settings"]
            assert {name: kept["global"][name] for name in document["global"]} == document["global"]
            assert kept["nodes"] == document["nodes"]
            assert kept["ui"] == document["ui"]
        except Exception:
            raise
        finally:
            pass

    def test_the_sample_has_every_setup(self, Sample_Server: ApiHarness) -> None:
        """The layout check looks at the setups of the sample, so it needs the real ones."""
        try:
            key = "GET /api/profiles"
            real = self.c_Send(Sample_Server, key, None)[1]["data"]
            assert SAMPLES[key]["data"]["profiles"] == real["profiles"]
        except Exception:
            raise
        finally:
            pass

    def test_the_denoise_status_has_the_fields_of_the_sample(self) -> None:
        """The one route the API harness has not, for a scripted PC without a graphics card."""
        try:
            router = ApiRouter()
            controller = DenoiseController(
                StubDeviceCatalog(()),
                lambda: InworldRuntimeState(False, ""),
                lambda: DenoiseApiWiring.s_GetNodeStatus(AudioGraphService()),
                StubModelAssetLocator(("dpdfnet2",)),
            )
            assert controller.m_register_routes(router)
            status, answer = router.m_dispatch(HttpMethod.GET, DENOISE_STATUS.split(" ")[1])
            assert status == 200
            assert self.c_Differences(SAMPLES[DENOISE_STATUS]["data"], answer["data"], "data") == []
        except Exception:
            raise
        finally:
            pass

    def test_the_hardware_report_has_the_fields_of_the_sample(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A scripted PC on which one model is close to the limit, so there is a warning."""
        try:
            monkeypatch.setattr(ComputerFacts, "s_GetCoreClasses", lambda: (0,) * 12)
            monkeypatch.setattr(ComputerFacts, "s_GetMemoryMb", lambda: 32000)
            monkeypatch.setattr(ComputerFacts, "s_GetProcessorName", lambda: "Ryzen 9 9900X")
            card = StubDeviceCatalog.s_Card(0, "NVIDIA GeForce RTX 3060", GpuVendor.NVIDIA, 12288)
            reader = HardwareFactReader(StubDeviceCatalog((card,)), is_windows=True)
            speeds = (ModelSpeedResult("dpdfnet8", "cpu", 8.2),)
            service = HardwareReportService(reader, lambda: speeds)
            assert service.m_check()
            report = service.m_get_report()
            assert report["warnings"] and report["graphics"]
            assert self.c_Differences(SAMPLES[HARDWARE]["data"], report, "data") == []
        except Exception:
            raise
        finally:
            pass

    def test_differences_are_noticed(self) -> None:
        """Missing field, other type, emptied list are reported; a value or empty sample not."""
        try:
            sample = {"gone": 1, "text": "a", "items": [{"id": "x"}], "none": None, "value": 1.5}
            real = {"text": 3, "items": [{"id": "y"}], "none": "b", "value": 2, "more": 0}
            assert sorted(self.c_Differences(sample, real, "data")) == [
                "data.gone is missing",
                "data.text has another type",
            ]
            assert self.c_Differences({"any": []}, {"any": [1]}, "data") == []
            assert self.c_Differences({"rows": [{"id": "x"}]}, {"rows": []}, "data") == [
                "data.rows is empty, so the fields of its entries are not compared"
            ]
        except Exception:
            raise
        finally:
            pass
