"""Which run "Automatic view" shows: the best NEAT or HYBRID network, else the best GRU."""

from typing import Any

from tools.vad_training.teacher_rating import TeacherRating


class ViewChooser:
    """While a NEAT or HYBRID run is active, the best rated NEAT or HYBRID network; else the GRU.

    Best is the highest rating. All NEAT and HYBRID runs of the round count, also ended ones, so
    the choice never steps back when a run ends. Until one of them has a rating, the best GRU
    stays. GRUs have a rule of their own and are compared only with each other. At an equal
    rating the run already shown stays.
    """

    ACTIVE: tuple[str, ...] = ("running", "paused")
    MODELS: tuple[str, ...] = ("neat", "hybrid")
    NOTHING: tuple[str, str] = ("", "")

    def __init__(self) -> None:
        """Nothing is shown yet."""
        try:
            self.__m_shown: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize ViewChooser") from exc
        finally:
            pass

    def m_choose(self, phases: list[tuple[str, list[dict[str, Any]]]]) -> tuple[str, str]:
        """Return (phase name, run folder) of the run to show; NOTHING when none has a rating."""
        try:
            rows = [(name, row) for name, group in phases for row in group]
            models = [(name, row) for name, row in rows
                      if row["spec"].get("kind") in self.MODELS]
            teachers = [(name, row) for name, row in rows if TeacherRating.s_Is(row["spec"])]
            active = any(row["state"] in self.ACTIVE for _, row in models)
            rated = [entry for entry in models if entry[1]["rating"] is not None]
            if not active or not rated:
                rated = [entry for entry in teachers if entry[1]["rating"] is not None]
            if not rated:
                return self.NOTHING
            name, best = max(
                rated,
                key=lambda entry: (entry[1]["rating"], entry[1]["folder"] == self.__m_shown),
            )
            self.__m_shown = best["folder"]
            return name, best["folder"]
        except (KeyError, TypeError, ValueError):
            return self.NOTHING
        finally:
            pass
