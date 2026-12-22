"""Finds the best number of hidden layers: train all, drop the weaker half, repeat."""

import math
from typing import Any


class LayerSearch:
    """Every network still taking part has had the same number of training steps.

    The search takes a share of the training time, split evenly between its stages. What counts at
    the end of a stage is the lowest dev loss reached during that stage.
    """

    def __init__(self, depths: list[int], share: float) -> None:
        """Bind the numbers of layers to compare and the share (0 to 1) of the time to use."""
        try:
            self.__m_depths: list[int] = list(depths)
            self.__m_share: float = share
            self.__m_stages: int = max(1, math.ceil(math.log2(max(1, len(depths)))))
            self.__m_stage: int = 0
            self.__m_scores: list[float] = [math.inf] * len(depths)
            self.__m_last: dict[int, float] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize LayerSearch") from exc
        finally:
            pass

    def m_is_open(self) -> bool:
        """Return True while several numbers of layers take part."""
        try:
            return len(self.__m_depths) > 1
        except Exception:
            return False
        finally:
            pass

    def m_note(self, scores: list[float]) -> bool:
        """Take the dev losses of the networks still taking part."""
        try:
            self.__m_scores = [
                min(old, new) for old, new in zip(self.__m_scores, scores, strict=True)
            ]
            self.__m_last.update(zip(self.__m_depths, self.__m_scores, strict=True))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_drop(self, used: float) -> list[int]:
        """Return the places of the networks that stay, or [] while the stage goes on."""
        try:
            due = self.__m_share * (self.__m_stage + 1) / self.__m_stages
            if not self.m_is_open() or used < due:
                return []
            order = sorted(range(len(self.__m_scores)), key=self.__m_scores.__getitem__)
            staying = sorted(order[: math.ceil(len(order) / 2)])
            self.__m_depths = [self.__m_depths[index] for index in staying]
            self.__m_scores = [math.inf] * len(staying)
            self.__m_stage += 1
            return staying
        except Exception:
            raise
        finally:
            pass

    def m_table(self) -> list[dict[str, Any]]:
        """Return every number of layers with its last loss and whether it still takes part."""
        try:
            return [
                {"layers": depth, "loss": round(loss, 4), "active": depth in self.__m_depths}
                for depth, loss in sorted(self.__m_last.items())
            ]
        except Exception:
            return []
        finally:
            pass
