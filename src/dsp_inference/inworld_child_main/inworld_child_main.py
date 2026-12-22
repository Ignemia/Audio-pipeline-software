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
    VERIFY_FLAG: str = "--verify"

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """argv: <channel name> <parent pid>, or --verify to measure this PC."""
        channel = SharedHopChannel(InferenceConstants.INWORLD_BLOCK_SAMPLES)
        try:
            handler = InworldHopHandler()
            if argv[:1] == [InworldChildMain.VERIFY_FLAG]:
                ready = handler.m_warm_up()
                report = {
                    "ok": ready.m_is_ok(),
                    "message": ready.m_get_message(),
                    "p99_ms": round(handler.m_get_warmup_p99_ms(), 2),
                    "delay_samples": handler.m_get_delay_samples(),
                }
                print(json.dumps(report), flush=True)
                return (
                    InworldChildMain.EXIT_OK if ready.m_is_ok() else InworldChildMain.EXIT_NOT_READY
                )
            if len(argv) != 2:
                return InworldChildMain.EXIT_USAGE
            attached = channel.m_attach(argv[0])
            if attached.m_is_err():
                print(attached.m_get_message(), file=sys.stderr)
                return InworldChildMain.EXIT_NOT_READY
            ready = handler.m_warm_up()
            if ready.m_is_err():
                print(ready.m_get_message(), file=sys.stderr, flush=True)
                channel.m_set_status(SharedHopChannel.STATUS_FAILED)
                return InworldChildMain.EXIT_NOT_READY
            print(ready.m_get_message(), flush=True)
            channel.m_set_status(
                SharedHopChannel.STATUS_READY,
                handler.m_get_delay_samples(),
                handler.m_get_warmup_p99_ms(),
            )
            channel.m_serve(handler, int(argv[1]))
            return InworldChildMain.EXIT_OK
        except Exception as exc:
            print(f"Inworld process failed: {exc}", file=sys.stderr, flush=True)
            channel.m_set_status(SharedHopChannel.STATUS_FAILED)
            return InworldChildMain.EXIT_NOT_READY
        finally:
            channel.m_close()
