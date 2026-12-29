"""AST rule: no blocking log calls in anything the audio threads run."""

import ast
from pathlib import Path

from tests.architecture.standards_validator.python_call_index import PythonCallIndex, Reach


class RtLogCallScanner:
    """Flags log calls and prints reachable from the audio path.

    The path starts at the block methods of the nodes and at the callbacks of the audio engine and
    goes through every call PythonCallIndex can resolve. Only DspLog.s_RtEvent and
    DspLog.s_RtException are allowed there; everything else on DspLog or RuntimeLog, `print` and
    `logging` take a lock or allocate and belong on control paths.
    """

    ROOT_NAMES: frozenset[str] = frozenset(
        {
            "m_process",
            "m_process_core",
            "__m_on_input_callback",
            "__m_dsp_worker_loop",
            "m_audio_callback",
        }
    )
    # Called by code of the audio path, but not while sound runs.
    CONTROL_SIDE: dict[str, str] = {
        "DenoiseInferenceWorker.m_step_sync": "runs only offline, without a worker thread",
        "ShadowCloneTable.__m_ensure_slot": "m_prepare_clones has built the clone before; "
        "when only its settings are copied, DspLog parks the messages of the audio thread",
        "DenoiseEngineSwitch.m_switch_in": "handed to the loader, whose own thread calls it",
        "WorkerThread.__m_main": "handed to a new thread as what that thread runs",
    }
    # The two marks stand at the start and the end of the audio thread and only keep its number.
    ALLOWED_DSP_CALLS: frozenset[str] = frozenset(
        {"s_RtEvent", "s_RtException", "s_MarkRealtimeThread", "s_UnmarkRealtimeThread"}
    )
    LOG_CLASSES: frozenset[str] = frozenset({"DspLog", "RuntimeLog"})
    FORBIDDEN_OWNERS: frozenset[str] = LOG_CLASSES | {"logging", "logger"}

    @staticmethod
    def c_ForbiddenName(call: ast.Call) -> str:
        """Return the name of a call that may not stand on the audio path; else ''."""
        try:
            called = call.func
            if isinstance(called, ast.Name):
                return called.id if called.id == "print" else ""
            if not isinstance(called, ast.Attribute) or not isinstance(called.value, ast.Name):
                return ""
            owner = called.value.id
            is_allowed = owner == "DspLog" and called.attr in RtLogCallScanner.ALLOWED_DSP_CALLS
            if owner not in RtLogCallScanner.FORBIDDEN_OWNERS or is_allowed:
                return ""
            return f"{owner}.{called.attr}"
        except Exception:
            raise
        finally:
            pass

    def m_find_reachable(self, root: Path) -> tuple[PythonCallIndex, dict[Reach, Reach | None]]:
        """Return the index of the code under root and all functions on the audio path."""
        try:
            index = PythonCallIndex(root)
            stop_at = self.LOG_CLASSES | self.CONTROL_SIDE.keys()
            return index, index.m_find_reachable(self.ROOT_NAMES, stop_at)
        except Exception:
            raise
        finally:
            pass

    def m_scan_tree(self, root: Path) -> list[str]:
        """Return 'file:line owner.function -> call' for every forbidden call on the audio path."""
        found: list[str] = []
        try:
            index, reached = self.m_find_reachable(root)
            for key in sorted({(owner, name) for owner, name, _ in reached}):
                for node in ast.walk(index.m_functions[key]):
                    if isinstance(node, ast.Call) and (name := self.c_ForbiddenName(node)):
                        place = f"{index.m_files[key]}:{node.lineno}"
                        found.append(f"{place} {key[0]}.{key[1]} -> {name}")
            return found
        except Exception:
            raise
        finally:
            pass
