"""Entry point of the Inworld process."""

import json
import sys

from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_hop_handler import InworldHopHandler
from src.dsp_inference.shared_hop_channel import SharedHopChannel


class InworldChildMain:
    """Warm up, report ready, answer hops until the parent stops or dies."""

    EXIT_OK: int = 0
    EXIT_USAGE: int = 1
    EXIT_NOT_READY: int = 2
    EXIT_FAILED: int = 3
    VERIFY_FLAG: str = "--verify"

    @staticmethod
    def s_Verify() -> int:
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
            return InworldChildMain.EXIT_OK if ready.m_is_ok() else InworldChildMain.EXIT_NOT_READY
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            return InworldChildMain.EXIT_NOT_READY
        finally:
            pass

    @staticmethod
    def s_Serve(channel_name: str, parent_pid: int) -> int:
        """Attach to the parent's channel, warm up and answer hops until the parent is done."""
        channel = SharedHopChannel(InferenceConstants.INWORLD_BLOCK_SAMPLES)
        try:
            handler = InworldHopHandler()
            attached = channel.m_attach(channel_name)
            if attached.m_is_err():
                print(attached.m_get_message(), file=sys.stderr)
                return InworldChildMain.EXIT_NOT_READY
            ready = handler.m_warm_up()
            if ready.m_is_err():
                print(ready.m_get_message(), file=sys.stderr, flush=True)
                channel.m_set_status(SharedHopChannel.STATUS_FAILED)
                return InworldChildMain.EXIT_NOT_READY
            print(ready.m_get_message(), flush=True)
            channel.m_set_status(SharedHopChannel.STATUS_READY, handler.m_get_delay_samples())
            if not channel.m_serve(handler, parent_pid):
                return InworldChildMain.EXIT_FAILED
            return InworldChildMain.EXIT_OK
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            channel.m_set_status(SharedHopChannel.STATUS_FAILED)
            return InworldChildMain.EXIT_NOT_READY
        finally:
            channel.m_close()

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """argv: <channel name> <parent pid>, or --verify to measure this PC."""
        try:
            if argv[:1] == [InworldChildMain.VERIFY_FLAG]:
                return InworldChildMain.s_Verify()
            if len(argv) != 2:
                return InworldChildMain.EXIT_USAGE
            return InworldChildMain.s_Serve(argv[0], int(argv[1]))
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            return InworldChildMain.EXIT_NOT_READY
        finally:
            pass
