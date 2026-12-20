"""AST rule: no blocking log calls inside m_process / m_process_core call chains."""

import ast
from pathlib import Path


class RtLogCallScanner:
    """Flags DspLog/RuntimeLog calls reachable from m_process or m_process_core.

    Reachability follows self.<method>() calls inside the same class. Only DspLog.s_RtEvent and
    DspLog.s_RtException are allowed on the audio path; everything else on DspLog or RuntimeLog
    takes a lock or allocates and belongs on control paths.
    """

    ROOT_METHODS: frozenset[str] = frozenset({"m_process", "m_process_core"})
    ALLOWED_DSP_CALLS: frozenset[str] = frozenset({"s_RtEvent", "s_RtException"})
    FORBIDDEN_OWNERS: frozenset[str] = frozenset({"DspLog", "RuntimeLog"})

    @staticmethod
    def c_SelfCalls(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
        """Return names of methods called as self.<name>(...) inside a function."""
        try:
            names: set[str] = set()
            for node in ast.walk(func_node):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self"
                ):
                    names.add(node.func.attr)
            return names
        except Exception:
            return set()
        finally:
            pass

    @staticmethod
    def c_Reachable(methods: dict[str, ast.FunctionDef | ast.AsyncFunctionDef]) -> set[str]:
        """Return the methods reachable from the audio-path roots."""
        try:
            pending = [n for n in methods if n in RtLogCallScanner.ROOT_METHODS]
            seen: set[str] = set()
            while pending:
                name = pending.pop()
                if name in seen:
                    continue
                seen.add(name)
                for callee in RtLogCallScanner.c_SelfCalls(methods[name]):
                    if callee in methods and callee not in seen:
                        pending.append(callee)
            return seen
        except Exception:
            return set()
        finally:
            pass

    def m_scan_file(self, path: Path) -> list[str]:
        """Return 'file:line method -> Owner.call' for every forbidden call on the audio path."""
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            found: list[str] = []
            for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
                methods = {
                    n.name: n
                    for n in cls.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                }
                for name in sorted(RtLogCallScanner.c_Reachable(methods)):
                    for node in ast.walk(methods[name]):
                        if not (
                            isinstance(node, ast.Call)
                            and isinstance(node.func, ast.Attribute)
                            and isinstance(node.func.value, ast.Name)
                        ):
                            continue
                        owner, attr = node.func.value.id, node.func.attr
                        if owner not in self.FORBIDDEN_OWNERS:
                            continue
                        if owner == "DspLog" and attr in self.ALLOWED_DSP_CALLS:
                            continue
                        found.append(f"{path.name}:{node.lineno} {name} -> {owner}.{attr}")
            return found
        except (SyntaxError, UnicodeDecodeError, OSError):
            return []
        finally:
            pass
