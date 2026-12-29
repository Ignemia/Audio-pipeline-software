"""The program inside the Inworld process, with a scripted torch and inworld package."""

import json
import os
import sys
import types
from unittest.mock import Mock

import numpy as np
import pytest

from src.dsp_inference import (
    HopChannelChild,
    HopChannelStatus,
    InferenceConstants,
    InworldHopHandler,
)
from src.dsp_inference.inworld_child_main import inworld_child_main
from src.dsp_inference.inworld_child_main.enums import InworldChildExit
from src.dsp_inference.inworld_child_main.inworld_child_main import InworldChildMain


class TestInworldChild:
    """Every way the warm-up ends reaches the app as a status and a message."""

    @staticmethod
    def c_Packages(monkeypatch: pytest.MonkeyPatch, has_cuda: bool = True) -> Mock:
        """Install a torch and a model that gives every block straight back."""
        try:
            torch = types.ModuleType("torch")
            cuda = Mock()
            cuda.is_available.return_value = has_cuda
            torch.__dict__.update(
                cuda=cuda, set_grad_enabled=Mock(), from_numpy=lambda samples: samples
            )

            def push(chunk: np.ndarray) -> Mock:
                """Wrap the samples like a tensor."""
                try:
                    tensor = Mock()
                    final = tensor.reshape.return_value.float.return_value.cpu.return_value
                    final.numpy.return_value = chunk
                    return tensor
                except Exception:
                    raise
                finally:
                    pass

            isolation = types.ModuleType("inworld.voice_isolation")
            isolator = Mock()
            isolator.return_value.stream.return_value.push.side_effect = push
            isolation.__dict__.update(VoiceIsolator=isolator)
            monkeypatch.setitem(sys.modules, "torch", torch)
            monkeypatch.setitem(sys.modules, "inworld", types.ModuleType("inworld"))
            monkeypatch.setitem(sys.modules, "inworld.voice_isolation", isolation)
            # No speed limit: a loaded test computer must not turn "ready" into "slow".
            monkeypatch.setattr(InferenceConstants, "INWORLD_SLOW_P99_MS", float("inf"))
            return isolator
        except Exception:
            raise
        finally:
            pass

    def test_warm_up_loads_the_streaming_model_on_the_card(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Ready, with the delay measured; a slow card still loads but is named."""
        try:
            isolator = self.c_Packages(monkeypatch)
            handler = InworldHopHandler()
            ready = handler.m_warm_up()
            assert ready.m_is_ok()
            assert ready.m_get_message() == InferenceConstants.MSG_INWORLD_READY
            assert handler.m_get_delay_samples() == 0
            assert isolator.call_args.kwargs["device"] == "cuda"
            assert isolator.call_args.kwargs["mode"] == "streaming"
            monkeypatch.setattr(InferenceConstants, "INWORLD_SLOW_P99_MS", -1.0)
            slow = InworldHopHandler().m_warm_up()
            assert slow.m_is_ok()
            assert slow.m_get_message().startswith(InferenceConstants.MSG_INWORLD_SLOW)
        except Exception:
            raise
        finally:
            pass

    def test_no_card_and_no_package_are_reasons(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without CUDA or without torch the warm-up says so."""
        try:
            self.c_Packages(monkeypatch, has_cuda=False)
            refused = InworldHopHandler().m_warm_up()
            assert refused.m_is_err()
            assert refused.m_get_message() == InferenceConstants.MSG_INWORLD_NO_CUDA
            monkeypatch.setitem(sys.modules, "torch", None)
            missing = InworldHopHandler().m_warm_up()
            assert missing.m_is_err()
            assert missing.m_get_message().startswith(InferenceConstants.MSG_INWORLD_START_FAILED)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_cuda", [True, False])
    def test_verify_prints_one_json_line(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        has_cuda: bool,
    ) -> None:
        """The installer reads the outcome from the line and from the exit code."""
        try:
            self.c_Packages(monkeypatch, has_cuda)
            code = InworldChildMain.s_Main([InworldChildMain.VERIFY_FLAG])
            report = json.loads(capsys.readouterr().out)
            assert code == (InworldChildExit.OK if has_cuda else InworldChildExit.NOT_READY)
            assert report["ok"] is has_cuda and report["delay_samples"] == 0
            assert report["message"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("argv", [[], ["channel"], ["channel", "1", "extra"]])
    def test_wrong_arguments_are_a_usage_error(self, argv: list[str]) -> None:
        """Nothing is opened."""
        try:
            assert InworldChildMain.s_Main(argv) == InworldChildExit.USAGE
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("has_cuda", "served", "code", "status"),
        [
            (False, True, InworldChildExit.NOT_READY, HopChannelStatus.FAILED),
            (True, True, InworldChildExit.OK, HopChannelStatus.READY),
            (True, False, InworldChildExit.FAILED, HopChannelStatus.READY),
        ],
    )
    def test_serving_publishes_the_status_of_the_warm_up(
        self,
        monkeypatch: pytest.MonkeyPatch,
        has_cuda: bool,
        served: bool,
        code: InworldChildExit,
        status: HopChannelStatus,
    ) -> None:
        """The app learns of a failed start at once; both handles are closed in every case."""
        try:
            self.c_Packages(monkeypatch, has_cuda)
            channel = Mock(spec=HopChannelChild)
            channel.m_attach.return_value.m_is_err.return_value = False
            channel.m_serve.return_value = served
            parent = Mock()
            monkeypatch.setattr(inworld_child_main, "HopChannelChild", lambda _size: channel)
            monkeypatch.setattr(inworld_child_main, "ProcessHandle", parent)
            assert InworldChildMain.s_Main(["channel", str(os.getpid())]) == code
            assert channel.m_set_status.call_args.args[0] == status
            assert channel.m_serve.called == has_cuda
            channel.m_close.assert_called_once_with()
            parent.return_value.m_close.assert_called_once_with()
        except Exception:
            raise
        finally:
            pass
