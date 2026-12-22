"""How many networks of which kind start a round (the user's recipe, plan FP1-TRAIN D42)."""

from typing import Any

from tools.vad_training.round_parents import RoundParents


class RoundRecipe:
    """A row is (first, second, children, enter, mutants).

    The children are crosses of both, or copies of the first when second is None. They enter
    themselves when enter is True; mutants is the number of changed copies made of each child.
    """

    PER_RUNNER: int = 2
    PER_LIKE: int = 2
    PER_LIKE_CHILD: int = 5
    PER_LIKE_RUNNER: int = 2
    OF_BEST: int = 10
    OF_OTHERS: int = 5
    WITH_GUEST: int = 5

    @staticmethod
    def s_Rows(parents: RoundParents) -> list[tuple[Any, Any, int, bool, int]]:
        """Return the rows; those of missing networks (no likes, no guests) are left out."""
        try:
            rule, best = RoundRecipe, parents.m_best
            rows: list[tuple[Any, Any, int, bool, int]] = [
                (genome, None, 1, True, 0) for genome in parents.m_unchanged()
            ]
            if best is None:
                return rows
            rows += [(best, other, rule.PER_RUNNER, True, 0) for other in parents.m_bests]
            rows += [(like, best, rule.PER_LIKE, True, rule.PER_LIKE_CHILD)
                     for like in parents.m_likes]
            rows += [(like, other, 1, True, rule.PER_LIKE_RUNNER)
                     for like in parents.m_likes for other in parents.m_bests]
            rows.append((best, None, 1, False, rule.OF_BEST))
            if parents.m_base is not None:
                rows.append((parents.m_base, None, 1, False, rule.OF_BEST))
            rows += [(genome, None, 1, False, rule.OF_OTHERS)
                     for genome in (*parents.m_bests, *parents.m_likes)]
            if parents.m_guest is not None:
                rows += [(genome, parents.m_guest, rule.WITH_GUEST, False, 1)
                         for genome in (best, *parents.m_likes)]
            return rows + [(best, guest, 1, False, 1) for guest in parents.m_guests]
        except Exception as exc:
            raise ValueError(f"no recipe for this round: {exc}") from exc
        finally:
            pass
