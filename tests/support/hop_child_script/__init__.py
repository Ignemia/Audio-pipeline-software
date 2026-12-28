"""Child process for hop channel tests: python __init__.py <channel> <parent pid> [delay_s].

RA_HOP_SIZE sets the samples per exchange (480 when unset).
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.dsp_inference import HopChannelStatus, SharedHopChannel  # noqa: E402
from src.win32 import ProcessHandle  # noqa: E402
from tests.support.echo_hop_handler import EchoHopHandler  # noqa: E402

if __name__ == "__main__":
    channel = SharedHopChannel(int(os.environ.get("RA_HOP_SIZE", "480")))
    if channel.m_attach(sys.argv[1]).m_is_ok():
        delay_s = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
        channel.m_set_status(HopChannelStatus.READY, 2944)
        with ProcessHandle(int(sys.argv[2]), ProcessHandle.ACCESS_SYNCHRONIZE) as parent:
            channel.m_serve(EchoHopHandler(delay_s), parent)
        channel.m_close()
