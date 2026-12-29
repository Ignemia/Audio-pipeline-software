"""A child that was closed must never be ended again by its old process id."""

import os
import sys
from pathlib import Path

import pytest

from src.dsp_inference import HopChannelParent, InferenceConstants, InworldChildProcess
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
