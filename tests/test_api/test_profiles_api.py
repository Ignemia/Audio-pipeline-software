"""GET /api/profiles and POST /api/profiles/apply against the real graph and nodes."""

import json
import threading
from pathlib import Path
from typing import Any

import pytest

from src.api import ApiRouter
from src.api.enums import HttpMethod
from src.app import SettingsApiWiring
from src.config import RuntimeEnvironmentPolicy, UsageProfileCatalog
from tests.support.persistent_api_harness import PersistentApiHarness

APPLY: str = "/api/profiles/apply"


class TestProfilesApi:
    """The profiles are registered next to the harness's own routes."""

    def test_profiles_apply_to_the_live_chain(self, tmp_path: Path) -> None:
        """Every profile passes the checks of the real nodes; wrong input changes nothing."""
        harness = PersistentApiHarness(tmp_path / "config", tmp_path / "rec")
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
            assert listed["current"] == "" and len(listed["profiles"]) == 6
            for item in listed["profiles"]:
                status, _ = self.c_Send(router, HttpMethod.POST, APPLY, {"profile": item["id"]})
                assert status == 200, item["id"]
                edges = harness.m_graph.m_get_edges()
                assert len(edges) == len(self.c_Chain(item["id"])) + 1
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
            for profile in UsageProfileCatalog.TEXTS:
                if profile.value == profile_id:
                    return UsageProfileCatalog.s_Get(profile)
            pytest.fail(profile_id)
        except Exception:
            raise
        finally:
            pass
