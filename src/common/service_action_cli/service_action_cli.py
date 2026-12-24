"""Command line of a tool whose commands each do one action."""

import sys
from collections.abc import Callable

from src.dsp_core import ServiceResult


class ServiceActionCli:
    """tool <action>: prints the message of the result; exit code 0 on success, else 1."""

    @staticmethod
    def s_Main(
        argv: list[str], tool: str, actions: dict[str, Callable[[], ServiceResult[bool]]]
    ) -> int:
        """Run the one action named in argv, or show how the tool is used."""
        try:
            if len(argv) != 1 or argv[0] not in actions:
                print(f"usage: {tool} {' | '.join(actions)}", file=sys.stderr)
                return 1
            result = actions[argv[0]]()
            print(result.m_get_message())
            return 0 if result.m_is_ok() else 1
        except Exception as exc:
            print(f"{tool} failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
