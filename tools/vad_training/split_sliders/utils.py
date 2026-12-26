"""How values that share one sum follow each other, scoped to SplitSliders."""

import math

Limits = dict[str, tuple[float, float]]
SMALL: float = 1e-9


def Split_Fit(values: dict[str, float], total: float, limits: Limits) -> dict[str, float]:
    """Return values with this sum and within their limits; they keep their ratio.

    Values that are all 0 become equal. A value at its limit stays there, the others share the
    rest. When no such values exist, the sum is missed.
    """
    try:
        open_, fitted, rest = dict(values), dict[str, float](), total
        while open_:
            whole = sum(open_.values())
            wanted = {name: rest * value / whole if whole > SMALL else rest / len(open_)
                      for name, value in open_.items()}
            bound = {name: min(limits[name][1], max(limits[name][0], value))
                     for name, value in wanted.items()}
            off = sum(bound.values()) - rest  # above 0: too much was raised to a lower limit
            stuck = [name for name in open_ if abs(bound[name] - wanted[name]) > SMALL
                     and (bound[name] > wanted[name]) == (off >= 0.0)]
            for name in stuck or list(open_):
                fitted[name] = bound[name]
                rest -= bound[name]
                del open_[name]
        return {name: fitted[name] for name in values}
    except (KeyError, TypeError) as exc:
        raise ValueError(f"these values cannot share {total:g}: {exc}") from exc
    finally:
        pass


def Split_Round(values: dict[str, float], step: float, limits: Limits) -> dict[str, float]:
    """Return the values in whole steps with the same sum; what is over goes to the nearest."""
    try:
        total = sum(values.values())
        made = {name: step * math.floor(value / step + SMALL) for name, value in values.items()}
        for name in sorted(values, key=lambda one: made[one] - values[one]):
            if total - sum(made.values()) >= step - SMALL and made[name] + step <= limits[name][1]:
                made[name] += step
        left = total - sum(made.values())
        if abs(left) > SMALL and made:  # a locked value is no whole step
            made[max(made, key=lambda one: made[one])] += left
        return made
    except (KeyError, TypeError, ZeroDivisionError) as exc:
        raise ValueError(f"these values cannot be rounded: {exc}") from exc
    finally:
        pass


def Split_Move(
    values: dict[str, float], name: str, wanted: float, locked: set[str], step: float,
    limits: Limits,
) -> dict[str, float]:
    """Return the values after one was moved: the ones that are not locked make room for it.

    It goes only as far as they can follow. Without any that can follow nothing changes.
    """
    try:
        free = {one: value for one, value in values.items() if one != name and one not in locked}
        if name in locked or not free:
            return dict(values)
        shared = values[name] + sum(free.values())
        least = max(limits[name][0], shared - sum(limits[one][1] for one in free))
        most = min(limits[name][1], shared - sum(limits[one][0] for one in free))
        moved = min(most, max(least, step * round(wanted / step)))
        others = Split_Round(Split_Fit(free, shared - moved, limits), step, limits)
        return {**values, name: moved, **others}
    except (KeyError, TypeError, ZeroDivisionError) as exc:
        raise ValueError(f"'{name}' cannot be moved: {exc}") from exc
    finally:
        pass
