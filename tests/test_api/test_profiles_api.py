"""GET /api/profiles and POST /api/profiles/apply against the real graph and nodes."""

import json
import threading
from pathlib import Path
from typing import Any

import pytest

from src.api import ApiRouter
from src.api.enums import HttpMethod
from src.app import SettingsApiWiring
from src.config import (
    EqPresetLibraryService,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
    UsageProfileCatalog,
)
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness
from tests.support.eq_preset_library_rig import EqPresetLibraryRig
from tests.support.wait_reporting_lock import WaitReportingLock

APPLY: str = "/api/profiles/apply"
WAIT_SEC: float = 5.0


class TestProfilesApi:
    """The profiles are registered next to the harness's own routes."""

    def test_a_profile_never_undoes_a_change_made_meanwhile(self, tmp_path: Path) -> None:
        """A preset saved by the writer before it must still be there after the profile."""
        harness = ApiHarness(
            tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        try:
            router = ApiRouter()
            write_lock = WaitReportingLock()
            shared_lock: Any = write_lock
            assert SettingsApiWiring.s_Register(
                router,
                harness.m_state_store,
                harness.m_hydrator,
                harness.m_graph,
                RuntimeEnvironmentPolicy(),
                lambda: True,
                shared_lock,
            )
            profile = next(iter(UsageProfileCatalog.s_Profiles())).value
            statuses: list[int] = []

            def apply_profile() -> bool:
                """Send the request the way a second browser tab would."""
                try:
                    reply = self.c_Send(router, HttpMethod.POST, APPLY, {"profile": profile})
                    statuses.append(reply[0])
                    return True
                except Exception:
                    raise
                finally:
                    pass

            worker = threading.Thread(target=apply_profile)
            with write_lock:
                worker.start()
                assert write_lock.m_waiting.wait(WAIT_SEC), "the profile did not wait its turn"
                library = EqPresetLibraryService(harness.m_state_store)
                assert library.m_save("Mine", EqPresetLibraryRig.s_Curve()).m_is_ok()
            worker.join(timeout=10)
            assert statuses == [200]
            kept = harness.m_state_store.m_get_document_snapshot().m_get_eq_presets()
            assert [own.m_get_title() for own in kept.m_get_own()] == ["Mine"]
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_profiles_apply_to_the_live_chain(self, tmp_path: Path) -> None:
        """Every profile passes the checks of the real nodes; wrong input changes nothing."""
        harness = ApiHarness(
            tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        try:
            router = ApiRouter()
            assert SettingsApiWiring.s_Register(
                router,
                harness.m_state_store,
                harness.m_hydrator,
                harness.m_graph,
                RuntimeEnvironmentPolicy(),
                lambda: True,
                threading.RLock(),
            )
            listed = self.c_Send(router, HttpMethod.GET, "/api/profiles")[1]
            assert "delay_ms" not in listed  # the page reads it from /api/state
            assert listed["current"] == "" and len(listed["profiles"]) == 6
            for item in listed["profiles"]:
                status, _ = self.c_Send(router, HttpMethod.POST, APPLY, {"profile": item["id"]})
                assert status == 200, item["id"]
                nodes = list(self.c_Chain(item["id"]))
                assert self.c_AssertApplied(router, harness, item["id"], nodes)
            earbuds: dict[str, object] = {"profile": "calls_and_care", "earbuds": True}
            assert self.c_Send(router, HttpMethod.POST, APPLY, earbuds)[0] == 200
            without_echo = [n for n in self.c_Chain("calls_and_care") if n != NodeIds.AEC]
            assert self.c_AssertApplied(router, harness, "calls_and_care", without_echo)
            before = harness.m_state_store.m_get_state_dict()
            wrong: tuple[dict[str, object], ...] = (
                {},
                {"profile": ""},
                {"profile": "x"},
                {"profile": "meetings", "earbuds": 1},
            )
            for body in wrong:
                assert self.c_Send(router, HttpMethod.POST, APPLY, body)[0] == 400
            assert harness.m_state_store.m_get_state_dict() == before
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    @staticmethod
    def c_AssertApplied(
        router: ApiRouter, harness: ApiHarness, profile_id: str, nodes: list[str]
    ) -> bool:
        """The profile is named as current and its nodes are wired in a row, in this order."""
        try:
            listed = TestProfilesApi.c_Send(router, HttpMethod.GET, "/api/profiles")[1]
            assert listed["current"] == profile_id
            order = [NodeIds.INPUT, *nodes, NodeIds.OUTPUT]
            edges = harness.m_graph.m_get_edges()
            wires = {(edge.m_get_source_id(), edge.m_get_target_id()) for edge in edges}
            assert len(edges) == len(order) - 1, profile_id
            assert wires == set(zip(order, order[1:], strict=False)), profile_id
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Send(
        router: ApiRouter, method: HttpMethod, path: str, body: dict[str, object] | None = None
    ) -> tuple[int, dict[str, Any]]:
        """Return the HTTP status and the data of a reply."""
        try:
            raw = b"" if body is None else json.dumps(body).encode()
            status, reply = router.m_dispatch(method, path, raw)
            data = reply.get("data")
            return status, data if isinstance(data, dict) else {}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Chain(profile_id: str) -> dict[str, dict[str, object]]:
        """Return the nodes a profile puts between microphone and output."""
        try:
            for profile in UsageProfileCatalog.s_Profiles():
                if profile.value == profile_id:
                    nodes = UsageProfileCatalog.s_Get(profile).m_get_data()
                    assert nodes is not None
                    return nodes
            pytest.fail(profile_id)
        except Exception:
            raise
        finally:
            pass
