"""Inworld at live speed through the real child process.

Opt-in, because it needs an idle graphics card: set RA_LIVE_GPU=1 after `run.ps1 install-inworld`.
"""

import os
import time

import numpy as np
import pytest

from src.dsp_inference import InworldChildProcess, InworldRuntimeLocator
from src.dsp_nodes.denoise import InworldEngine

STATE = InworldRuntimeLocator().m_probe().m_get_data()
INSTALLED = STATE is not None and STATE.m_installed


@pytest.mark.skipif(
    not (INSTALLED and os.environ.get("RA_LIVE_GPU") == "1"),
    reason="needs the Inworld runtime, an idle GPU and RA_LIVE_GPU=1",
)
class TestInworldLive:
    """60 s of hops fed every 10 ms, as the pipeline would."""

    def test_real_time_on_this_gpu(self) -> None:
        """Slowest 1% of the 20 ms blocks below 12 ms and under 1% late on an idle card."""
        engine = InworldEngine(InworldChildProcess(), block_timeout_ms=50.0)
        try:
            started = engine.m_start()
            assert started.m_is_ok(), started.m_get_message()
            noise = np.random.default_rng(1)
            hop_out = np.zeros(480, np.float32)
            times = []
            failures = 0
            began_all = time.perf_counter()
            for index in range(6000):
                due = began_all + index * 0.01
                time.sleep(max(due - time.perf_counter(), 0.0))
                hop_in = (noise.standard_normal(480) * 0.05).astype(np.float32)
                began = time.perf_counter()
                if not engine.m_process_hop(hop_in, hop_out):
                    failures += 1
                if index % 2 == 1:
                    times.append((time.perf_counter() - began) * 1000.0)
                assert np.all(np.isfinite(hop_out))
            late = float(np.mean(np.array(times) > 18.0))
            p99 = float(np.percentile(times, 99))
            print(
                f"p50 {np.median(times):.2f} ms, p99 {p99:.2f} ms, late {late:.2%}, "
                f"failed {failures}, delay {engine.m_get_core_latency_samples()} samples"
            )
            assert failures == 0 and p99 < 12.0 and late < 0.01
        except Exception:
            raise
        finally:
            engine.m_close()
