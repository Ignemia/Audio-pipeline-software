"""PUT /api/settings with a document that names the removed ResonantVAD detector."""

from pathlib import Path

from src.config import RuntimeEnvironmentMode, SettingsSchemaConstants
from tests.support.api_harness import ApiHarness


class TestRemovedDetectorApi:
    """A whole settings document may come from an export of an older version."""

    def test_a_whole_document_is_taken_over_with_silero(self, tmp_path: Path) -> None:
        """The gate runs Silero and the answer says what was replaced."""
        harness = ApiHarness(
            tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        try:
            code, answer = harness.m_request_json(
                "PUT",
                "/api/settings",
                {"nodes": {"speech_gate": {"params": {"backend": "resonant_cnn"}}}},
            )
            assert code == 200
            assert SettingsSchemaConstants.MSG_DETECTOR_REMOVED in str(answer["message"])
            saved = harness.m_request_json("GET", "/api/settings")[1]
            assert "resonant" not in str(saved["data"]["settings"]["nodes"]).lower()
        except Exception:
            raise
        finally:
            harness.m_shutdown()
