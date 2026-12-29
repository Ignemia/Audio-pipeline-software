"""A read that fails answers with an error, never with an empty part and success."""

from http import HTTPStatus
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.api import DenoiseController
from src.config import RuntimeEnvironmentPolicy
from src.dsp_graph import AudioGraphService
from src.dsp_inference import InferenceDevice, InferenceDeviceInfo, InworldRuntimeState
from tests.support.api_harness import ApiHarness


class TestUnreadableAnswers:
    """GET routes answer 500 when what they describe cannot be read."""

    @staticmethod
    def c_Fail(*_args: object, **_kwargs: object) -> object:
        """Stand in for a read that fails."""
        try:
            raise OSError("broken")
        except OSError:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("owner", "method"),
        [
            (AudioGraphService, "m_get_plan_with_edges"),
            (RuntimeEnvironmentPolicy, "m_get_locked_ids"),
        ],
    )
    def test_graph_and_state_answer_500(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        owner: type,
        method: str,
    ) -> None:
        """No empty graph and no empty environment with success."""
        try:
            harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
            try:
                monkeypatch.setattr(owner, method, self.c_Fail)
                for route in ("/api/graph", "/api/state"):
                    code, answer = harness.m_request_json("GET", route)
                    assert code == HTTPStatus.INTERNAL_SERVER_ERROR, (route, answer)
            finally:
                harness.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_denoise_status_without_the_model_list_is_an_error(self) -> None:
        """A model list that cannot be read is not sent as no models."""
        try:
            devices = MagicMock()
            devices.m_list.return_value = (
                InferenceDeviceInfo(InferenceDevice.CPU, "cpu", "CPU"),
            )
            locator = MagicMock()
            locator.m_resolve.side_effect = OSError("broken")
            controller = DenoiseController(
                devices,
                lambda: InworldRuntimeState(),
                MagicMock(),
                locator,
            )
            assert controller.m_get_status({}, {}).m_is_err()
        except Exception:
            raise
        finally:
            pass
