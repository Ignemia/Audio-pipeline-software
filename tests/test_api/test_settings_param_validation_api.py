"""Invalid saved node parameters: PUT rejects them, hydration keeps the rest (M12 review item 2)."""

import copy
from http import HTTPStatus
from pathlib import Path
from typing import Any

import pytest

from src.api import ApiResponseKeys, ApiRouteConstants
from src.config import SettingsJsonKeys, StateStoreConstants, StateStoreJsonKeys
from src.config.node_settings_model import NodeSettingsModel
from src.dsp_core import DspLog, NodeConfigMode, ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.parsed_document import ParsedDocument
from tests.support.review_fix_constants import ReviewFixConstants as C


class TestSettingsParamValidationApi:
    """One bad value must never silently discard a node's whole saved config."""

    @staticmethod
    def c_DocWithBadGate(h: ApiHarness) -> dict[str, object]:
        """Return the live settings document with a bad gate hold and good attack, disabled."""
        try:
            code, resp = h.m_request_json("GET", C.SETTINGS_PATH)
            assert code == HTTPStatus.OK
            doc = copy.deepcopy(resp["data"][ApiResponseKeys.SETTINGS])
            gate = doc[SettingsJsonKeys.NODES][C.GATE_ID]
            gate[SettingsJsonKeys.PARAMS][C.GOOD_KEY] = C.GOOD_VALUE
            gate[SettingsJsonKeys.PARAMS][C.BAD_KEY] = C.BAD_VALUE
            gate[SettingsJsonKeys.ENABLED] = False
            return doc
        except Exception:
            raise
        finally:
            pass

    def test_put_settings_rejects_invalid_parameter_before_saving(self, tmp_path: Path) -> None:
        """Verify PUT /api/settings answers 400 and leaves saved and live state unchanged."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            gate = h.m_graph.m_get_node(C.GATE_ID).m_get_data()
            assert gate is not None
            before = gate.m_get_all_parameters()
            code, _ = h.m_request_json(
                "PUT", C.SETTINGS_PATH, {"settings": self.c_DocWithBadGate(h)}
            )
            assert code == HTTPStatus.BAD_REQUEST
            assert gate.m_get_all_parameters() == before and gate.m_is_enabled()
            saved = h.m_state_store.m_get_document_snapshot().m_get_nodes()[C.GATE_ID]
            assert saved.m_get_params().get(C.BAD_KEY) != C.BAD_VALUE
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_put_settings_upgrades_a_document_of_an_older_version(self, tmp_path: Path) -> None:
        """Verify an old document is checked after its upgrade, when its keys have today's names."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = h.m_state_store.m_get_state_dict()
            doc[SettingsJsonKeys.SCHEMA_VERSION] = 5
            nodes = doc[SettingsJsonKeys.NODES]
            assert isinstance(nodes, dict)
            params = nodes["denoise"][SettingsJsonKeys.PARAMS]
            params.pop("device")
            params["adapter"] = 1
            code, resp = h.m_request_json("PUT", C.SETTINGS_PATH, {"settings": doc})
            assert code == HTTPStatus.OK, resp
            saved = h.m_state_store.m_get_document_snapshot().m_get_nodes()["denoise"]
            assert "adapter" not in saved.m_get_params()
            assert "device" in saved.m_get_params()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_put_settings_keeps_every_section_the_document_leaves_out(
        self, tmp_path: Path
    ) -> None:
        """A document with the global values alone changes no node, wire, card or window."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc: dict[str, Any] = h.m_state_store.m_get_state_dict()
            doc[SettingsJsonKeys.NODES][C.GATE_ID][SettingsJsonKeys.ENABLED] = False
            doc[SettingsJsonKeys.GRAPH][SettingsJsonKeys.EDGES].pop(0)
            doc[SettingsJsonKeys.LAYOUT][SettingsJsonKeys.NODE_POSITIONS]["node-eq"]["x"] = 7.0
            doc[SettingsJsonKeys.UI][SettingsJsonKeys.WINDOW_WIDTH] = 1601
            code, resp = h.m_request_json("PUT", C.SETTINGS_PATH, {"settings": doc})
            assert code == HTTPStatus.OK, resp
            before = h.m_state_store.m_get_state_dict()
            partial = {SettingsJsonKeys.GLOBAL: {SettingsJsonKeys.BUFFER_SIZE: 256}}
            code, resp = h.m_request_json("PUT", C.SETTINGS_PATH, partial)
            assert code == HTTPStatus.OK, resp
            after: dict[str, Any] = h.m_state_store.m_get_state_dict()
            assert after[SettingsJsonKeys.GLOBAL][SettingsJsonKeys.BUFFER_SIZE] == 256
            for section in (
                SettingsJsonKeys.NODES,
                SettingsJsonKeys.GRAPH,
                SettingsJsonKeys.LAYOUT,
                SettingsJsonKeys.UI,
            ):
                assert after[section] == before[section], section
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_hydration_drops_only_the_invalid_key_and_warns(self, tmp_path: Path) -> None:
        """Verify a saved file with one bad value keeps the node's other params and enabled."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = ParsedDocument.s_Of(self.c_DocWithBadGate(h))
            hyd = h.m_hydrator.m_hydrate_runtime(doc)
            data = hyd.m_get_data()
            assert hyd.m_is_ok() and isinstance(data, dict), hyd.m_get_message()
            warnings = data[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings, list)
            assert any(
                str(w).startswith(StateStoreConstants.MSG_SAVED_PARAMS_REJECTED)
                and f"{C.GATE_ID}.{C.BAD_KEY}" in str(w)
                for w in warnings
            )
            gate = h.m_graph.m_get_node(C.GATE_ID).m_get_data()
            assert gate is not None
            params = gate.m_get_all_parameters()
            assert params[C.GOOD_KEY] == C.GOOD_VALUE
            assert params.get(C.BAD_KEY) != C.BAD_VALUE
            assert not gate.m_is_enabled()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    @pytest.mark.parametrize("case", C.COUPLED_CASES, ids=lambda case: str(case[0]))
    def test_bad_value_keeps_rules_that_link_keys(
        self, tmp_path: Path, case: tuple[str, dict[str, object], dict[str, object]]
    ) -> None:
        """KD-028: one bad key gives the same other values as a saved node without that key."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            nid, good, bad = case
            node = h.m_graph.m_get_node(nid).m_get_data()
            assert node is not None
            results = []
            for params in (good, {**good, **bad}):
                saved = NodeSettingsModel(node_id=nid, mode=NodeConfigMode.BASIC, params=params)
                res = h.m_hydrator.m_apply_node_settings({nid: saved}, NodeConfigMode.BASIC)
                results.append((node.m_get_all_parameters(), res.m_get_data()))
            (expected, clean), (actual, rejected) = results
            assert clean == [] and rejected is not None and len(rejected) == 1
            assert actual == expected
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_import_stores_no_rejected_value_so_later_saves_work(self, tmp_path: Path) -> None:
        """Verify an import with a bad value does not lock out the next full PUT."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, exported = h.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == HTTPStatus.OK
            document = exported["data"][ApiResponseKeys.DOCUMENT]
            params = document[SettingsJsonKeys.NODES][C.GATE_ID][SettingsJsonKeys.PARAMS]
            params[C.BAD_KEY] = C.BAD_VALUE
            code, body = h.m_request_json("POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, document)
            assert code == HTTPStatus.OK, body
            saved = h.m_state_store.m_get_document_snapshot().m_get_nodes()[C.GATE_ID]
            assert saved.m_get_params().get(C.BAD_KEY) != C.BAD_VALUE
            code, resp = h.m_request_json("GET", C.SETTINGS_PATH)
            assert code == HTTPStatus.OK
            live = resp["data"][ApiResponseKeys.SETTINGS]
            assert h.m_request_json("PUT", C.SETTINGS_PATH, {"settings": live})[0] == HTTPStatus.OK
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_strip_removes_only_rejected_keys(self, tmp_path: Path) -> None:
        """Verify the startup/import cleanup keeps valid values, enabled and mode."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc = ParsedDocument.s_Of(self.c_DocWithBadGate(h))
            cleaned, removed = h.m_hydrator.m_strip_invalid_params(doc)
            gate = cleaned.m_get_nodes()[C.GATE_ID]
            assert removed == 1 and C.BAD_KEY not in gate.m_get_params()
            assert gate.m_get_params()[C.GOOD_KEY] == C.GOOD_VALUE
            assert not gate.m_is_enabled()
            assert h.m_hydrator.m_strip_invalid_params(cleaned)[1] == 0
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_value_failing_only_on_apply_keeps_the_later_keys(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify an apply-time failure drops one key, not every key after it."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            gate = h.m_graph.m_get_node(C.GATE_ID).m_get_data()
            assert gate is not None
            original = gate.m_set_parameter

            def fail_one_key(name: str, value: object) -> ServiceResult[bool]:
                """Fail APPLY_FAIL_KEY the way a missing model fails a backend switch."""
                try:
                    if name == C.APPLY_FAIL_KEY:
                        return ServiceResult.s_Err(C.BOOM)
                    return original(name, value)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(gate, "m_set_parameter", fail_one_key)
            res = h.m_hydrator.m_apply_node_settings(
                {
                    C.GATE_ID: NodeSettingsModel(
                        node_id=C.GATE_ID,
                        params={
                            C.APPLY_FAIL_KEY: C.APPLY_FAIL_VALUE,
                            C.GOOD_KEY: C.GOOD_VALUE,
                        },
                    )
                },
                NodeConfigMode.BASIC,
            )
            assert res.m_is_ok()
            assert res.m_get_data() == [f"{C.GATE_ID}.{C.APPLY_FAIL_KEY}: {C.BOOM}"]
            assert gate.m_get_all_parameters()[C.GOOD_KEY] == C.GOOD_VALUE
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_one_failing_node_does_not_stop_the_others(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify a raising node is reported and the remaining nodes are still applied."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            aec = h.m_graph.m_get_node(C.AEC_ID).m_get_data()
            gate = h.m_graph.m_get_node(C.GATE_ID).m_get_data()
            assert aec is not None and gate is not None

            def explode() -> bool:
                """Raise from the node's reset."""
                try:
                    raise RuntimeError(C.BOOM)
                except Exception:
                    raise
                finally:
                    pass

            logged: list[str] = []
            monkeypatch.setattr(
                DspLog, "s_Error", lambda *_args, exc=None: not logged.append(str(exc))
            )
            monkeypatch.setattr(aec, "m_reset", explode)
            res = h.m_hydrator.m_apply_node_settings(
                {
                    C.GATE_ID: NodeSettingsModel(
                        node_id=C.GATE_ID, params={C.GOOD_KEY: C.GOOD_VALUE}
                    )
                },
                NodeConfigMode.BASIC,
            )
            assert res.m_is_err()
            assert res.m_get_data() == [f"{C.AEC_ID}: {StateStoreConstants.MSG_NODE_BROKE}"]
            assert logged == [C.BOOM]
            assert gate.m_get_all_parameters()[C.GOOD_KEY] == C.GOOD_VALUE
        except Exception:
            raise
        finally:
            h.m_shutdown()
