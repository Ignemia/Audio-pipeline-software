"""After an import the live audio, the saved settings and the report say the same."""

from collections.abc import Iterator
from http import HTTPStatus
from pathlib import Path

import pytest

from src.api import ApiRouteConstants
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness


class TestSettingsImportLiveApi:
    """Imports over HTTP into a running app."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test, on the default settings."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @pytest.mark.parametrize(
        ("node_id", "named", "expected"),
        [
            (NodeIds.DENOISE, {"limit": 40.0}, {"limit": 40.0, "preset": "custom"}),
            (NodeIds.DENOISE, {"preset": "strong"}, {"limit": 42.0, "preset": "strong"}),
            (
                NodeIds.SPEECH_GATE,
                {"preset": "whisper_sensitive"},
                {"preset": "whisper_sensitive", "onThresh": 0.35, "offThresh": 0.22},
            ),
            (
                NodeIds.SPEECH_GATE,
                {"sensitivity": 80.0},
                {"preset": "custom", "sensitivity": 80.0, "onThresh": 0.32, "offThresh": 0.17},
            ),
        ],
    )
    def test_a_named_value_wins_over_the_current_ones_linked_to_it(
        self, node_id: str, named: dict[str, object], expected: dict[str, object]
    ) -> None:
        """The node and the settings file hold the value of the file and what follows from it."""
        try:
            code, reply = self.m_harness.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"nodes": {node_id: {"params": named}}},
            )
            assert code == HTTPStatus.OK
            saved = reply["data"]["settings"]["nodes"][node_id]["params"]
            live_node = self.m_harness.m_graph.m_get_node(node_id).m_get_data()
            assert live_node is not None
            live = live_node.m_get_all_parameters()
            assert {key: saved[key] for key in expected} == expected
            assert {key: live[key] for key in saved} == saved
        except Exception:
            raise
        finally:
            pass
