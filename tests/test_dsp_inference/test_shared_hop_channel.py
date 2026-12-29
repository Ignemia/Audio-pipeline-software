"""Hop channel: hops arrive in order, slow replies time out, the child never outlives us."""

import importlib
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_inference import HopChannelChild, HopChannelParent, HopChannelStatus
from src.dsp_inference.inworld_child_main import InworldChildMain
from src.dsp_inference.inworld_child_main.enums import InworldChildExit
from src.win32 import ProcessHandle
from tests.support.echo_hop_handler import EchoHopHandler

SUPPORT = Path(__file__).resolve().parents[1] / "support"


@pytest.mark.skipif(not HopChannelParent.s_IsSupported(), reason="named events need Windows")
class TestHopChannel:
    """Real child processes; no GPU needed."""

    def test_round_trip_and_timeout(self) -> None:
        """Replies match requests and a late reply is discarded."""
        channel = HopChannelParent()
        child = None
        try:
            name = channel.m_create().m_get_data()
            script = str(SUPPORT / "hop_child_script" / "__init__.py")
            child = subprocess.Popen([sys.executable, script, str(name), str(os.getpid()), "1.0"])
            deadline = time.perf_counter() + 30.0
            while channel.m_get_status() != HopChannelStatus.READY:
                assert time.perf_counter() < deadline and child.poll() is None
                time.sleep(0.02)
            assert channel.m_get_delay_samples() == 2944
            hop_out = np.zeros(480, np.float32)
            for index in range(300):
                hop_in = np.full(480, float(index), np.float32)
                assert channel.m_exchange(hop_in, hop_out, 5000.0)
                assert hop_out[0] == 2.0 * index
            slow = np.full(480, -1.0, np.float32)
            assert not channel.m_exchange(slow, hop_out, 20.0)
            assert channel.m_exchange(np.full(480, 7.0, np.float32), hop_out, 10000.0)
            assert hop_out[0] == 14.0
            assert channel.m_request_reset()
            assert not channel.m_wait_for_reset(20.0)  # the reset takes 1 s
            assert channel.m_wait_for_reset(10000.0)
            assert channel.m_exchange(np.full(480, 8.0, np.float32), hop_out, 5000.0)
            assert hop_out[0] == 16.0
            assert channel.m_request_stop()
            assert child.wait(timeout=10.0) == 0
        except Exception:
            raise
        finally:
            if child is not None and child.poll() is None:
                child.kill()
            channel.m_close()

    def test_serve_says_whether_it_was_told_to_end(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """True after a stop; False without a parent handle and after a failed hop."""
        parent = HopChannelParent()
        child = HopChannelChild()
        handler = EchoHopHandler(0.0)
        ended: list[bool] = []

        app = ProcessHandle(os.getpid(), ProcessHandle.ACCESS_SYNCHRONIZE)

        def serve() -> bool:
            """Run the child's loop and keep its answer."""
            ended.append(child.m_serve(handler, app))
            return True

        try:
            assert child.m_attach(str(parent.m_create().m_get_data())).m_is_ok()
            assert not child.m_serve(handler, ProcessHandle(0))  # no handle to the parent
            assert child.m_set_status(HopChannelStatus.READY)
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            assert parent.m_exchange(np.zeros(480, np.float32), np.zeros(480, np.float32), 5000.0)
            assert parent.m_request_stop()
            server.join(timeout=10.0)
            assert ended == [True]
            monkeypatch.setattr(handler, "m_handle", Mock(return_value=False))  # it fails
            assert child.m_set_status(HopChannelStatus.READY)
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            hop_out = np.zeros(480, np.float32)
            assert not parent.m_exchange(np.zeros(480, np.float32), hop_out, 500.0)
            server.join(timeout=10.0)
            assert ended == [True, False]
        except Exception:
            raise
        finally:
            app.m_close()
            child.m_close()
            parent.m_close()

    def test_a_failed_reset_is_never_reported_as_done(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The model would go on with the old sound; a failed child is started again instead."""
        parent = HopChannelParent()
        child = HopChannelChild()
        handler = EchoHopHandler(0.0)
        app = ProcessHandle(os.getpid(), ProcessHandle.ACCESS_SYNCHRONIZE)
        server: threading.Thread | None = None
        try:
            monkeypatch.setattr(handler, "m_reset", Mock(return_value=False))
            assert child.m_attach(str(parent.m_create().m_get_data())).m_is_ok()
            assert child.m_set_status(HopChannelStatus.READY)
            server = threading.Thread(target=child.m_serve, args=(handler, app), daemon=True)
            server.start()
            assert parent.m_request_reset()
            assert not parent.m_wait_for_reset(5000.0)
            assert parent.m_get_status() == HopChannelStatus.FAILED
            server.join(timeout=10.0)
            assert not server.is_alive()
        except Exception:
            raise
        finally:
            parent.m_request_stop()
            if server is not None:
                server.join(timeout=10.0)
            app.m_close()
            child.m_close()
            parent.m_close()

    def test_child_opens_the_app_before_the_warm_up(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The handle exists before the slow part, and is what the loop watches."""
        try:
            steps = Mock()
            steps.channel.return_value.m_attach.return_value = ServiceResult.s_Ok(True, "")
            steps.handler.return_value.m_warm_up.return_value = ServiceResult.s_Ok(True, "")
            module = "src.dsp_inference.inworld_child_main.inworld_child_main."
            monkeypatch.setattr(module + "HopChannelChild", steps.channel)
            monkeypatch.setattr(module + "InworldHopHandler", steps.handler)
            monkeypatch.setattr(module + "ProcessHandle", steps.app)
            assert InworldChildMain.s_Serve("hops", 1234) == InworldChildExit.OK
            names = [name for name, _, _ in steps.mock_calls]
            assert names.index("app") < names.index("handler().m_warm_up")
            watched = steps.channel.return_value.m_serve.call_args.args[1]
            assert watched is steps.app.return_value
        except Exception:
            raise
        finally:
            pass

    def test_the_parent_script_gives_up_on_a_dead_child(self, tmp_path: Path) -> None:
        """The test below then fails at once; a script that waits for ever would hang the run."""
        try:
            broken = tmp_path / "broken_child.py"
            broken.write_text("raise SystemExit(3)\n", encoding="utf-8")
            script = str(SUPPORT / "orphan_parent_script" / "__init__.py")
            ended = subprocess.run(
                [sys.executable, script, str(broken)],
                capture_output=True,
                text=True,
                timeout=60.0,
                check=False,
            )
            assert ended.returncode == 1 and ended.stdout == ""
            assert "did not get ready" in ended.stderr and "exit code 3" in ended.stderr
        except Exception:
            raise
        finally:
            pass

    def test_child_exits_with_parent(self) -> None:
        """Killing the parent ends the child."""
        script = str(SUPPORT / "orphan_parent_script" / "__init__.py")
        parent = subprocess.Popen([sys.executable, script], stdout=subprocess.PIPE, text=True)
        try:
            assert parent.stdout is not None
            # Loaded by name: psutil ships no type stubs.
            psutil = importlib.import_module("psutil")
            child_pid = int(parent.stdout.readline())
            assert psutil.pid_exists(child_pid)
            parent.kill()
            parent.wait(timeout=10.0)
            deadline = time.perf_counter() + 10.0
            while psutil.pid_exists(child_pid) and time.perf_counter() < deadline:
                time.sleep(0.05)
            assert not psutil.pid_exists(child_pid)
        except Exception:
            raise
        finally:
            if parent.poll() is None:
                parent.kill()
