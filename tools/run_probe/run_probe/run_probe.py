"""Fetch an answer of the running app and name its speech gate, for run.sh."""

import json
import sys
import urllib.request


class RunProbe:
    """Stands in for curl and wget, and reads the health answer."""

    GET_COMMAND: str = "get"
    GATE_COMMAND: str = "gate"
    USAGE: str = "Usage: python tools/run_probe/__init__.py get URL TIMEOUT_S | gate"
    MSG_UNREADABLE: str = "unknown (health answer not readable)"
    MSG_NO_GATE: str = "unknown (speech gate not in the chain?)"

    @staticmethod
    def s_Main(args: list[str]) -> int:
        """Run one command; a failed GET ends with 1 and prints nothing."""
        try:
            if len(args) == 3 and args[0] == RunProbe.GET_COMMAND:
                # the app runs on this computer: a proxy of the network cannot reach it
                direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with direct.open(args[1], timeout=float(args[2])) as answer:
                    sys.stdout.write(answer.read().decode())
                return 0
            if args == [RunProbe.GATE_COMMAND]:
                print(RunProbe.s_DescribeSpeechGate(sys.stdin.read()))
                return 0
            print(RunProbe.USAGE, file=sys.stderr)
            return 2
        except (OSError, ValueError):
            return 1
        finally:
            pass

    @staticmethod
    def s_DescribeSpeechGate(health: str) -> str:
        """Name the first speech gate of the answer of GET /api/health."""
        try:
            nodes = json.loads(health)["data"]["vad"]["nodes"]
            gate = nodes[0] if nodes else {}
            if not gate.get("backend"):
                return RunProbe.MSG_NO_GATE
            loaded = "true" if gate.get("model_loaded") else "false"
            return f"{gate['backend']} (model_loaded: {loaded})"
        except (ValueError, KeyError, TypeError):
            return RunProbe.MSG_UNREADABLE
        finally:
            pass
