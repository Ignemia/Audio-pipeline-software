"""Entry point of the Inworld process."""

import json
import sys

from src.dsp_inference.enums import HopChannelStatus
from src.dsp_inference.hop_channel_child import HopChannelChild
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_child_main.enums import InworldChildExit
from src.dsp_inference.inworld_hop_handler import InworldHopHandler
from src.win32 import ProcessHandle


class InworldChildMain:
    """Warm up, report ready, answer hops until the parent stops or dies."""

    VERIFY_FLAG: str = "--verify"

    @staticmethod
    def s_Verify() -> InworldChildExit:
        """Warm up once and print delay and speed of this computer as one JSON line."""
        try:
            handler = InworldHopHandler()
            ready = handler.m_warm_up()
            report = {
                "ok": ready.m_is_ok(),
                "message": ready.m_get_message(),
                "p99_ms": round(handler.m_get_warmup_p99_ms(), 2),
                "delay_samples": handler.m_get_delay_samples(),
            }
            print(json.dumps(report), flush=True)
            return InworldChildExit.OK if ready.m_is_ok() else InworldChildExit.NOT_READY
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            return InworldChildExit.NOT_READY
        finally:
            pass

    @staticmethod
    def s_Serve(channel_name: str, parent_pid: int) -> InworldChildExit:
        """Attach to the parent's channel, warm up and answer hops until the parent is done."""
        channel: HopChannelChild | None = None
        parent: ProcessHandle | None = None
        try:
            channel = HopChannelChild(InferenceConstants.INWORLD_BLOCK_SAMPLES)
            # Opened before the warm-up of up to two minutes: the app's id may be reused.
            parent = ProcessHandle(parent_pid, ProcessHandle.ACCESS_SYNCHRONIZE)
            handler = InworldHopHandler()
            attached = channel.m_attach(channel_name)
            if attached.m_is_err():
                print(attached.m_get_message(), file=sys.stderr)
                return InworldChildExit.NOT_READY
            ready = handler.m_warm_up()
            if ready.m_is_err():
                print(ready.m_get_message(), file=sys.stderr, flush=True)
                channel.m_set_status(HopChannelStatus.FAILED)
                return InworldChildExit.NOT_READY
            print(ready.m_get_message(), flush=True)
            channel.m_set_status(HopChannelStatus.READY, handler.m_get_delay_samples())
            if not channel.m_serve(handler, parent):
                return InworldChildExit.FAILED
            return InworldChildExit.OK
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            if channel is not None:
                channel.m_set_status(HopChannelStatus.FAILED)
            return InworldChildExit.NOT_READY
        finally:
            if parent is not None:
                parent.m_close()
            if channel is not None:
                channel.m_close()

    @staticmethod
    def s_Main(argv: list[str]) -> InworldChildExit:
        """argv: <channel name> <parent pid>, or --verify to measure this PC."""
        try:
            if argv[:1] == [InworldChildMain.VERIFY_FLAG]:
                return InworldChildMain.s_Verify()
            if len(argv) != 2:
                return InworldChildExit.USAGE
            channel_name, parent_pid = argv
            return InworldChildMain.s_Serve(channel_name, int(parent_pid))
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            return InworldChildExit.NOT_READY
        finally:
            pass
