"""Decides how far the winner of a HYBRID run can be made smaller."""

import pickle
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.network_simplifier import NetworkSimplifier


class NetworkPruner:
    """Cut, train again, judge: a smaller version stays when it costs few rating points.

    The points are counted from the best rating seen, so many small losses do not add up. After a
    refusal the next cut is half as large. Ratings are those without the cut for size: for a network
    far too large that cut hides everything else, and any loss of quality would pass. When cuts
    become tiny the rest of the time is training.
    """

    CUT: float = 0.2
    LEAST: float = 0.04

    def __init__(self, genome: Any, allowed: float) -> None:
        """Start with the winner; allowed is the loss in rating points (0 to 100)."""
        try:
            self.__m_kept: Any = genome
            self.__m_allowed: float = allowed / 100.0
            self.__m_top: float = 0.0
            self.__m_share: float = 0.0
            self.__m_rating: float = 0.0
            self.__m_judged: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize NetworkPruner") from exc
        finally:
            pass

    def m_next(self) -> Any:
        """Return the version to train next: first the winner itself, then smaller ones."""
        try:
            version = pickle.loads(pickle.dumps(self.__m_kept))
            if self.__m_judged and self.__m_share:
                NetworkSimplifier.s_Cut(version, self.__m_share)
            return version
        except Exception:
            raise
        finally:
            pass

    def m_offer(self, genome: Any, rating: float) -> bool:
        """Judge a trained version; True when it is the network to keep."""
        try:
            first, self.__m_judged = not self.__m_judged, True
            self.__m_top = max(self.__m_top, rating)
            smaller = not first and self.__m_share > 0.0  # else it only trained: it must be better
            limit = self.__m_top - self.__m_allowed if smaller else self.__m_rating
            good = rating >= limit
            if first:
                self.__m_share = self.CUT if self.__m_allowed > 0.0 else 0.0
            elif not good:
                self.__m_share = self.__m_share / 2.0 if self.__m_share > self.LEAST else 0.0
            if good:
                self.__m_kept, self.__m_rating = genome, rating
            return good
        except Exception:
            raise
        finally:
            pass

    def m_start_from(self, rating: float) -> bool:
        """Set the rating that the winner had before the final training."""
        try:
            self.__m_top = self.__m_rating = rating
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
