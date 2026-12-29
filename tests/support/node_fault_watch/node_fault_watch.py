"""Remembers every block in which a node failed, whoever ran the node."""

import traceback

import pytest

from src.dsp_core import NodeFaultState


class NodeFaultWatch:
    """A failing node hands its input back, so only this record shows that nothing was processed."""

    MARKER: str = "expects_node_faults"

    def __init__(self) -> None:
        """Start without a failure."""
        try:
            self.__m_failures: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_install(self, patch: pytest.MonkeyPatch) -> bool:
        """Record each failure that any node reports to its fault state."""
        try:
            record_failure = NodeFaultState.m_record_failure

            def Record_Failure(
                state: NodeFaultState, error: BaseException, param_version: int
            ) -> bool:
                """Keep where the node failed, then report it as before."""
                try:
                    frame = traceback.extract_tb(error.__traceback__)[-1:]
                    place = f"{frame[0].filename}:{frame[0].lineno}" if frame else "unknown place"
                    self.__m_failures.append(f"{type(error).__name__}: {error} ({place})")
                    return record_failure(state, error, param_version)
                except Exception:
                    raise
                finally:
                    pass

            patch.setattr(NodeFaultState, "m_record_failure", Record_Failure)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_failures(self) -> list[str]:
        """Return one line per failed block."""
        try:
            return list(self.__m_failures)
        except Exception:
            raise
        finally:
            pass
