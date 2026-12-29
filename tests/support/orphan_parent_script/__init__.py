"""Parent process for the orphan test: starts a hop child, prints its pid and waits to be killed.

python __init__.py [child script]
Ends with a message and exit code 1 when the child does not get ready.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.dsp_inference import HopChannelParent, HopChannelStatus  # noqa: E402

READY_TIMEOUT_S = 30.0

if __name__ == "__main__":
    channel = HopChannelParent()
    created = channel.m_create()
    if created.m_is_err():
        sys.exit(f"no hop channel: {created.m_get_message()}")
    echo_script = Path(__file__).resolve().parents[1] / "hop_child_script" / "__init__.py"
    script = sys.argv[1] if len(sys.argv) > 1 else str(echo_script)
    child = subprocess.Popen(
        [sys.executable, script, str(created.m_get_data()), str(os.getpid())]
    )
    deadline = time.monotonic() + READY_TIMEOUT_S
    while (status := channel.m_get_status()) != HopChannelStatus.READY:
        is_late = time.monotonic() > deadline
        if is_late or child.poll() is not None or status == HopChannelStatus.FAILED:
            child.kill()
            sys.exit(f"the hop child did not get ready: {status!r}, exit code {child.poll()}")
        time.sleep(0.02)
    print(child.pid, flush=True)
    time.sleep(60.0)
