"""An import leaves the nodes it does not name as they are, whatever the order of their values."""

import json
from collections.abc import Iterator
from http import HTTPStatus
from pathlib import Path

import pytest

from src.api import ApiRouteConstants
from src.app.saved_settings_applier import SavedSettingsApplier
from src.config import SettingsDocumentEditor, SettingsSchemaConstants
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness


class TestImportValueOrderApi:
    """A preset chooses values of its node; these tests name it before and after them."""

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

    def test_a_preset_named_again_is_saved_as_it_is_live_and_stays_so(self) -> None:
        """Neither an import for another node nor the next start changes the speech gate again."""
        try:
            h = self.m_harness
            gate_id, key = NodeIds.SPEECH_GATE, "hangoverMs"
            assert h.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, gate_id, params={"preset": "conversation", key: 900.0}
                )
            ).m_is_ok()
            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()
            live_node = h.m_graph.m_get_node(gate_id).m_get_data()
            assert live_node is not None

            seen: list[object] = []
            for node_id, named in (
                (gate_id, {"preset": "conversation"}),
                (NodeIds.GATE, {"thresh": -31.0}),
            ):
                code, reply = h.m_request_json(
                    "POST",
                    ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                    {"nodes": {node_id: {"params": named}}},
                )
                assert code == HTTPStatus.OK
                seen.append(reply["data"]["settings"]["nodes"][gate_id]["params"][key])
                seen.append(live_node.m_get_all_parameters()[key])
            assert SavedSettingsApplier(h.m_state_store, h.m_hydrator).m_apply().m_is_ok()
            seen.append(live_node.m_get_all_parameters()[key])

            assert seen == [300.0] * 5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("node_id", "written"),
        [
            (NodeIds.SPEECH_GATE, {"hangoverMs": 900.0, "preset": "conversation"}),
            (NodeIds.SPEECH_GATE, {"onThresh": 0.4, "sensitivity": 80.0}),
            (NodeIds.DENOISE, {"limit": 40.0, "preset": "strong"}),
            (NodeIds.LIMITER, {"release": 77.0, "reactionMode": "smooth"}),
        ],
    )
    def test_an_import_for_another_node_keeps_what_the_start_read_from_the_file(
        self, tmp_path: Path, node_id: str, written: dict[str, object]
    ) -> None:
        """The value of a hand-written file stays, also with its preset named after it."""
        started: ApiHarness | None = None
        try:
            config_dir = tmp_path / "written by hand"
            config_dir.mkdir()
            content = {
                "schema_version": SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                "nodes": {node_id: {"params": written}},
            }
            (config_dir / "settings.json").write_text(json.dumps(content), encoding="utf-8")
            started = ApiHarness(config_dir, tmp_path / "rec2")
            live_node = started.m_graph.m_get_node(node_id).m_get_data()
            assert live_node is not None
            at_start = live_node.m_get_all_parameters()
            named = next(iter(written))
            assert at_start[named] == written[named]

            code, _reply = started.m_request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {"nodes": {NodeIds.GATE: {"params": {"thresh": -31.0}}}},
            )

            assert code == HTTPStatus.OK
            assert live_node.m_get_all_parameters() == at_start
        except Exception:
            raise
        finally:
            if started is not None:
                started.m_shutdown()
