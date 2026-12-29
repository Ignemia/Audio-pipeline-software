"""What one hop through SharedHopChannel costs on top of the model.

Opt-in, because a busy computer fails it: set RA_SPEED_CHECK=1.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from src.dsp_inference import HopChannelStatus, SharedHopChannel

SUPPORT = Path(__file__).resolve().parents[1] / "support"


@pytest.mark.skipif(
    not (SharedHopChannel.s_IsSupported() and os.environ.get("RA_SPEED_CHECK") == "1"),
    reason="needs Windows named events, an idle computer and RA_SPEED_CHECK=1",
)
class TestHopChannelSpeed:
    """A real child process that only doubles the samples."""

    def test_the_usual_round_trip_is_below_2_ms(self) -> None:
        """The median of 300 hops."""
        channel = SharedHopChannel()
        child = None
        try:
            name = channel.m_create().m_get_data()
            script = str(SUPPORT / "hop_child_script" / "__init__.py")
            child = subprocess.Popen([sys.executable, script, str(name), str(os.getpid())])
            deadline = time.perf_counter() + 30.0
            while channel.m_get_status() != HopChannelStatus.READY:
                assert time.perf_counter() < deadline and child.poll() is None
                time.sleep(0.02)
            hop_in, hop_out = np.ones(480, np.float32), np.zeros(480, np.float32)
            times = []
            for _ in range(300):
                began = time.perf_counter()
                assert channel.m_exchange(hop_in, hop_out, 500.0)
                times.append(time.perf_counter() - began)
            assert float(np.percentile(times, 50)) < 0.002
            assert channel.m_request_stop()
        except Exception:
            raise
        finally:
            if child is not None and child.poll() is None:
                child.kill()
            channel.m_close()
