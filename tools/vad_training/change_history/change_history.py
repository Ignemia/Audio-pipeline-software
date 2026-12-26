"""Remembers what was changed, to take it back and to do it again."""

from collections.abc import Iterable
from typing import Any

Step = dict[str, tuple[Any, Any]]


class ChangeHistory:
    """A step holds, for every part that changed, its value before and after.

    Steps are found by comparing states, so no part has to report its changes. What changed
    meanwhile without the user belongs to no step and is left alone.
    """

    MOST: int = 5  # steps that can be taken back

    def __init__(self, state: dict[str, Any]) -> None:
        """Begin with a state."""
        try:
            self.__m_now: dict[str, Any] = dict(state)
            self.__m_done: list[Step] = []
            self.__m_undone: list[Step] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChangeHistory") from exc
        finally:
            pass

    def m_look(self, state: dict[str, Any], others: Iterable[str] = ()) -> bool:
        """Remember what is different now as one step; others are parts not changed by the user."""
        try:
            left = set(others)
            step = {name: (self.__m_now[name], value) for name, value in state.items()
                    if name not in left and value != self.__m_now[name]}
            self.__m_now = dict(state)
            if step:
                self.__m_done = [*self.__m_done, step][-self.MOST :]
                self.__m_undone = []
            return bool(step)
        except Exception as exc:
            raise ValueError(f"the change cannot be remembered: {exc}") from exc
        finally:
            pass

    def m_count(self, back: bool) -> int:
        """Return how many steps can be taken back, or done again."""
        try:
            return len(self.__m_done if back else self.__m_undone)
        except Exception:
            raise
        finally:
            pass

    def m_next(self, back: bool) -> dict[str, Any]:
        """Return the values to put in place for the next step; empty without one."""
        try:
            steps = self.__m_done if back else self.__m_undone
            return {name: pair[0 if back else 1] for name, pair in steps[-1].items()} if (
                steps) else {}
        except Exception:
            raise
        finally:
            pass

    def m_move(self, back: bool, state: dict[str, Any], kept: bool = True) -> bool:
        """The next step is in place, and this is the state now; not kept forgets the step."""
        try:
            source, target = (self.__m_done, self.__m_undone) if back else (
                self.__m_undone, self.__m_done)
            step = source.pop()
            if kept:
                target.append(step)
            self.__m_now = dict(state)
            return kept
        except IndexError:
            return False
        finally:
            pass
