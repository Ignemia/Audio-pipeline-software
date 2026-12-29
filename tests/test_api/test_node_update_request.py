"""PUT /api/nodes/{id}: what a payload asks for."""

from pathlib import Path

import pytest

from src.api import NodeUpdateRequest
from src.config import RuntimeEnvironmentMode
from tests.support.api_harness import ApiHarness


class TestNodeUpdateRequest:
    """Node values stand under 'params' or beside the other keys."""

    @pytest.mark.parametrize("junk", ["junk", None, [1.0]], ids=["text", "null", "list"])
    def test_params_that_are_no_object_are_refused(self, tmp_path: Path, junk: object) -> None:
        """The body used to count as node values then, the key 'params' among them."""
        try:
            h = ApiHarness(
                tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            try:
                code, body = h.m_request_json("PUT", "/api/nodes/eq", {"params": junk})
                assert code == 400, body
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("payload", "preset", "is_cleared"),
        [
            ({"params": {}}, None, False),
            ({"active_preset": " Warm ", "params": {}}, "Warm", False),
            ({"active_preset": None, "params": {}}, None, True),
            ({"params": {"_activePreset": "Warm"}}, None, False),
            ({"active_preset": "", "params": {"_activePreset": "Warm"}}, None, True),
            ({"_activePreset": "Warm"}, None, False),
        ],
    )
    def test_preset_of_a_payload(
        self, payload: dict[str, object], preset: str | None, is_cleared: bool
    ) -> None:
        """A preset key with no usable name clears the saved preset."""
        try:
            request = NodeUpdateRequest.s_Parse(payload).m_get_data()
            assert request is not None
            assert request.m_active_preset == preset
            assert request.m_clear_active_preset is is_cleared
        except Exception:
            raise
        finally:
            pass
