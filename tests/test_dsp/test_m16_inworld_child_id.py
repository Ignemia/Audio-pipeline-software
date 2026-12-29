"""A child that was closed must never be ended again by its old process id."""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.dsp_inference import (
    HopChannelParent,
    HopChannelStatus,
    InferenceConstants,
    InworldChildProcess,
)
from src.dsp_nodes.denoise import InworldEngine
from tests.support import hop_child_script

HANG: str = "import time\ntime.sleep(20)\n"


@pytest.mark.skipif(not HopChannelParent.s_IsSupported(), reason="named events need Windows")
class TestInworldChildId:
    """A real small child process instead of the model."""

    def test_hung_restart_ends_no_old_id(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Windows may have given the old id to another program."""
        script = tmp_path / "child.py"
        monkeypatch.setenv("RA_HOP_SIZE", "960")
        monkeypatch.setattr(InferenceConstants, "INWORLD_STOP_TIMEOUT_S", 0.2)
        engine = InworldEngine(
            InworldChildProcess(
                child_script=hop_child_script.__file__, python_path=sys.executable
            )
        )
        try:
            started = engine.m_start()
            assert started.m_is_ok(), started.m_get_message()
            engine.m_close()
            script.write_text(HANG)
            child = vars(engine)["_InworldEngine__m_child"]
            monkeypatch.setattr(child, "_InworldChildProcess__m_script", str(script))
            monkeypatch.setattr(child, "_InworldChildProcess__m_start_timeout_s", 0.5)
            ended: list[int] = []
            monkeypatch.setattr(os, "kill", lambda pid, _: ended.append(pid))
            assert engine.m_start().m_is_err()
            assert ended == []
        except Exception:
            raise
        finally:
            engine.m_close()

    @pytest.mark.parametrize("is_ended", [True, False])
    def test_a_close_that_meets_trouble_releases_everything(
        self, monkeypatch: pytest.MonkeyPatch, is_ended: bool
    ) -> None:
        """The child ends just before it is killed, or the driver holds it: nothing stays open."""
        child = InworldChildProcess(
            child_script=hop_child_script.__file__, python_path=sys.executable
        )
        real: subprocess.Popen | None = None
        try:
            monkeypatch.setenv("RA_HOP_SIZE", "960")
            assert child.m_start().m_is_ok()
            parts = vars(child)
            real = parts["_InworldChildProcess__m_process"]
            log = parts["_InworldChildProcess__m_log"]
            assert real is not None
            late = subprocess.TimeoutExpired("inworld", 2.0)
            stuck = Mock()
            stuck.wait.side_effect = [late, 0] if is_ended else [late, late]
            monkeypatch.setattr(child, "_InworldChildProcess__m_process", stuck)
            monkeypatch.setattr(os, "kill", Mock(side_effect=ProcessLookupError))
            assert child.m_close() is is_ended
            stuck.kill.assert_called_once_with()
            assert log.closed and not child.m_is_alive()
            assert child.m_get_process_handle().m_is_err()
            real.wait(timeout=10.0)  # it saw the stop request
        except Exception:
            raise
        finally:
            if real is not None and real.poll() is None:
                real.kill()
            child.m_close()

    def test_a_child_that_reported_a_failure_is_dead(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Its process still unloads the model, but a restart need not wait for that."""
        child = InworldChildProcess(
            child_script=hop_child_script.__file__, python_path=sys.executable
        )
        try:
            monkeypatch.setenv("RA_HOP_SIZE", "960")
            assert child.m_start().m_is_ok() and child.m_is_alive()
            failed = Mock(return_value=HopChannelStatus.FAILED)
            monkeypatch.setattr(HopChannelParent, "m_get_status", failed)
            assert not child.m_is_alive()
        except Exception:
            raise
        finally:
            child.m_close()
