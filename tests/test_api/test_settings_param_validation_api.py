"""Invalid saved node parameters: PUT rejects them, hydration keeps the rest (M12 review item 2)."""

import copy
from pathlib import Path

from src.api import ApiResponseKeys
from src.config import SettingsJsonKeys, StateStoreConstants, StateStoreJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.review_fix_constants import ReviewFixConstants as C


class TestSettingsParamValidationApi:
    """One bad value must never silently discard a node's whole saved config."""

    @staticmethod
    def c_DocWithBadGate(h: M11GateApiHarness) -> dict[str, object]:
        """Return the live settings document with a bad gate hold and good attack, disabled."""
        try:
            code, resp = h.m_request_json("GET", C.SETTINGS_PATH)
            assert code == C.HTTP_OK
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
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            gate = h.m_graph.m_get_node(C.GATE_ID).m_get_data()
            assert gate is not None
            before = gate.m_get_all_parameters()
            code, _ = h.m_request_json(
                "PUT", C.SETTINGS_PATH, {"settings": self.c_DocWithBadGate(h)}
            )
            assert code == C.HTTP_BAD_REQUEST
            assert gate.m_get_all_parameters() == before and gate.m_is_enabled()
            saved = h.m_state_store.m_get_document_snapshot().m_get_nodes()[C.GATE_ID]
            assert saved.m_get_params().get(C.BAD_KEY) != C.BAD_VALUE
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_hydration_drops_only_the_invalid_key_and_warns(self, tmp_path: Path) -> None:
        """Verify a saved file with one bad value keeps the node's other params and enabled."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            doc_res = UserSettingsDocument.s_FromDict(self.c_DocWithBadGate(h))
            doc = doc_res.m_get_data()
            assert doc_res.m_is_ok() and doc is not None, doc_res.m_get_message()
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
