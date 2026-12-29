"""Parent process for the orphan test: starts a hop child, prints its pid and waits to be killed."""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.dsp_inference import HopChannelParent, HopChannelStatus  # noqa: E402

if __name__ == "__main__":
    channel = HopChannelParent()
    name = channel.m_create().m_get_data()
    script = str(Path(__file__).resolve().parents[1] / "hop_child_script" / "__init__.py")
    child = subprocess.Popen([sys.executable, script, str(name), str(os.getpid())])
    while channel.m_get_status() != HopChannelStatus.READY:
        time.sleep(0.02)
    print(child.pid, flush=True)
    time.sleep(60.0)
