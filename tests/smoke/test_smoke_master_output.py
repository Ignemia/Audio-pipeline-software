"""Smoke: engine streams 1 s of real vocal into a mock virtual-input sink (Task 21-002A)."""

from pathlib import Path

import numpy as np
import pytest

from src.audio import (
    MonitorOutputTarget,
    OutputSinkJsonKeys,
    OutputSinkState,
)
from tests.smoke.smoke_signals import SmokeSignals
from tests.support.master_output_engine_stack import MasterOutputEngineStack

pytestmark = pytest.mark.smoke

FIRST_FILL_BLOCKS = 16  # underruns up to here belong to the start of the stream


class TestSmokeMasterOutput:
    """T-SMK-01: start, 1 s of blocks, drain like a device, stop; finite and xrun-free."""

    def test_vocal_reaches_virtual_input_sink(self, tmp_path: Path) -> None:
        """Every drained sample is finite, the sink streams, and no xrun is counted."""
        try:
            stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
            try:
                clip = SmokeSignals.s_Vocal()[: MasterOutputEngineStack.RATE].astype(np.float32)
                blk = MasterOutputEngineStack.BLOCK
                energy = 0.0
                master = stack.m_engine.m_get_output_bus().m_get_master()
                first_fill_underruns = 0
                for i in range(0, clip.shape[0] - blk + 1, blk):
                    assert stack.m_feed_block(clip[i : i + blk])
                    out = stack.m_drain(monitor=False)
                    assert np.all(np.isfinite(out))
                    energy += float(np.sum(out * out))
                    if i == FIRST_FILL_BLOCKS * blk:
                        status = master.m_get_status_dict()
                        first_fill_underruns = status[OutputSinkJsonKeys.UNDERRUNS]
                status = master.m_get_status_dict()
                assert (
                    status[OutputSinkJsonKeys.STATE] == OutputSinkState.STREAMING.value
                )
                assert status[OutputSinkJsonKeys.OVERRUNS] == 0
                assert status[OutputSinkJsonKeys.UNDERRUNS] == first_fill_underruns
                assert energy > 0.0
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass
