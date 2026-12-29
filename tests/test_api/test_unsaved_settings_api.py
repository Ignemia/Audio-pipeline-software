"""What the page is told when a change cannot be written to the settings file."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.support.api_harness import ApiHarness
from tests.support.refusing_settings_repository import RefusingSettingsRepository

GATE_CHAIN: dict[str, object] = {
    "active_nodes": ["input", "gate", "output"],
    "edges": [
        {"fromNode": "node-input", "toNode": "node-gate", "toPin": "pin-in"},
        {"fromNode": "node-gate", "toNode": "node-output", "toPin": "pin-in"},
    ],
}


class TestUnsavedSettingsApi:
    """A full disk is reported, the old file stays whole, and later changes are saved again."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test, with a saved file and no room for another one."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert started.m_request_json("POST", "/api/settings/save", {})[0] == 200
            self.m_file: Path = started.m_repo.m_get_settings_path()
            self.m_saved: bytes = self.m_file.read_bytes()
            started.m_repo.m_is_full = True
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize(
        ("method", "path", "body"),
        [
            ("POST", "/api/graph/edges", GATE_CHAIN),
            ("PUT", "/api/nodes/gate", {"params": {"thresh": -31.0}}),
            ("POST", "/api/audition", {"selected_node_ids": ["gate"]}),
            ("PUT", "/api/global", {"app_mode": "adv"}),
        ],
    )
    def test_live_change_that_is_not_saved_is_reported(
        self, method: str, path: str, body: dict[str, object]
    ) -> None:
        """The answer is an error with the reason; the same request works with room again."""
        try:
            h = self.m_harness
            code, reply = h.m_request_json(method, path, body)
            assert (code, reply["message"]) == (500, RefusingSettingsRepository.REFUSAL)
            assert self.m_file.read_bytes() == self.m_saved

            h.m_repo.m_is_full = False
            assert h.m_request_json(method, path, body)[0] == 200
            assert self.m_file.read_bytes() != self.m_saved
        except Exception:
            raise
        finally:
            pass
