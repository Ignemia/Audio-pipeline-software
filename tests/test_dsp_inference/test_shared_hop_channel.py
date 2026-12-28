"""SharedHopChannel: hops arrive in order, slow replies time out, the child never outlives us."""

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

from src.dsp_inference import SharedHopChannel
from tests.support.echo_hop_handler import EchoHopHandler

SUPPORT = Path(__file__).resolve().parents[1] / "support"


@pytest.mark.skipif(not SharedHopChannel.s_IsSupported(), reason="named events need Windows")
class TestSharedHopChannel:
    """Real child processes; no GPU needed."""

    def test_round_trip_and_timeout(self) -> None:
        """Replies match requests, a late reply is discarded and overhead stays small."""
        channel = SharedHopChannel()
        child = None
        try:
            name = channel.m_create().m_get_data()
            script = str(SUPPORT / "hop_child_script" / "__init__.py")
            child = subprocess.Popen([sys.executable, script, str(name), str(os.getpid()), "0.3"])
            deadline = time.perf_counter() + 30.0
            while channel.m_get_status() != SharedHopChannel.STATUS_READY:
                assert time.perf_counter() < deadline and child.poll() is None
                time.sleep(0.02)
            assert channel.m_get_delay_samples() == 2944
            hop_out = np.zeros(480, np.float32)
            times = []
            for index in range(300):
                hop_in = np.full(480, float(index), np.float32)
                began = time.perf_counter()
                assert channel.m_exchange(hop_in, hop_out, 500.0)
                times.append(time.perf_counter() - began)
                assert hop_out[0] == 2.0 * index
            assert float(np.percentile(times, 50)) < 0.002
            slow = np.full(480, -1.0, np.float32)
            assert not channel.m_exchange(slow, hop_out, 20.0)
            assert channel.m_exchange(np.full(480, 7.0, np.float32), hop_out, 2000.0)
            assert hop_out[0] == 14.0
            assert channel.m_request_reset()
            assert not channel.m_wait_for_reset(20.0)  # the reset takes 0.3 s
            assert channel.m_wait_for_reset(2000.0)
            assert channel.m_exchange(np.full(480, 8.0, np.float32), hop_out, 100.0)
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
        parent = SharedHopChannel()
        child = SharedHopChannel()
        handler = EchoHopHandler(0.0)
        ended: list[bool] = []

        def serve() -> bool:
            """Run the child's loop and keep its answer."""
            ended.append(child.m_serve(handler, os.getpid()))
            return True

        try:
            assert child.m_attach(str(parent.m_create().m_get_data())).m_is_ok()
            assert not child.m_serve(handler, 0)  # no handle to the parent
            assert child.m_set_status(SharedHopChannel.STATUS_READY)
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            assert parent.m_exchange(np.zeros(480, np.float32), np.zeros(480, np.float32), 5000.0)
            assert parent.m_request_stop()
            server.join(timeout=10.0)
            assert ended == [True]
            monkeypatch.setattr(handler, "m_handle", Mock(return_value=False))  # it fails
            assert child.m_set_status(SharedHopChannel.STATUS_READY)
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            hop_out = np.zeros(480, np.float32)
            assert not parent.m_exchange(np.zeros(480, np.float32), hop_out, 500.0)
            server.join(timeout=10.0)
            assert ended == [True, False]
        except Exception:
            raise
        finally:
            child.m_close()
            parent.m_close()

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
