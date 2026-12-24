"""Which run "Automatic view" shows: NEAT or HYBRID while one of them works, else the GRU."""

from typing import Any

from tools.vad_training.view_chooser import ViewChooser


class TestViewChooser:
    """Rows as the window reads them; only kind, state, rating and folder count."""

    @staticmethod
    def c_Phases(*runs: tuple[str, str, float | None]) -> list[tuple[str, list[dict[str, Any]]]]:
        """Return phases from (folder "kind<number>", state, rating) of each run."""
        try:
            phases: dict[str, list[dict[str, Any]]] = {"NEAT": [], "GRU": [], "HYBRID": []}
            for folder, state, rating in runs:
                kind = folder.rstrip("0123456789")
                row = {"folder": folder, "spec": {"kind": kind}, "state": state, "rating": rating}
                phases[kind.upper()].append(row)
            return list(phases.items())
        except Exception:
            raise
        finally:
            pass

    def test_the_best_gru_while_no_neat_or_hybrid_is_active(self) -> None:
        """Ended and waiting NEAT runs do not count, however good they are."""
        try:
            phases = self.c_Phases(
                ("gru1", "running", 0.6), ("gru2", "finished", 0.8),
                ("neat1", "finished", 0.99), ("hybrid1", "waiting", None),
            )
            assert ViewChooser().m_choose(phases) == ("GRU", "gru2")
        except Exception:
            raise
        finally:
            pass

    def test_the_gru_stays_until_an_active_model_has_a_rating(self) -> None:
        """A NEAT run that has just started shows nothing yet."""
        try:
            phases = self.c_Phases(("gru1", "running", 0.6), ("neat1", "running", None))
            assert ViewChooser().m_choose(phases) == ("GRU", "gru1")
        except Exception:
            raise
        finally:
            pass

    def test_neat_and_hybrid_beat_every_gru_rating(self) -> None:
        """The rules differ: a higher GRU rating means nothing next to a NEAT rating."""
        try:
            for state in ("running", "paused"):
                phases = self.c_Phases(("gru1", "running", 0.9), ("neat1", state, 0.3))
                assert ViewChooser().m_choose(phases) == ("NEAT", "neat1")
        except Exception:
            raise
        finally:
            pass

    def test_a_better_one_is_taken_and_a_weaker_one_never(self) -> None:
        """The best network found stays, also when its run has ended meanwhile."""
        try:
            chooser = ViewChooser()
            first = self.c_Phases(("neat1", "running", 0.7), ("hybrid1", "running", 0.6))
            assert chooser.m_choose(first) == ("NEAT", "neat1")
            better = self.c_Phases(("neat1", "running", 0.7), ("hybrid1", "running", 0.75))
            assert chooser.m_choose(better) == ("HYBRID", "hybrid1")
            ended = self.c_Phases(("neat1", "running", 0.7), ("hybrid1", "finished", 0.75))
            assert chooser.m_choose(ended) == ("HYBRID", "hybrid1")
        except Exception:
            raise
        finally:
            pass

    def test_an_equal_rating_keeps_the_run_shown(self) -> None:
        """No jumping between two runs that are just as good."""
        try:
            chooser = ViewChooser()
            alone = self.c_Phases(("neat1", "running", 0.5), ("neat2", "running", 0.7))
            assert chooser.m_choose(alone) == ("NEAT", "neat2")
            equal = self.c_Phases(("neat1", "running", 0.7), ("neat2", "running", 0.7))
            assert chooser.m_choose(equal) == ("NEAT", "neat2")
        except Exception:
            raise
        finally:
            pass

    def test_nothing_without_any_rating(self) -> None:
        """No rating at all, or no runs: the window is left alone."""
        try:
            phases = self.c_Phases(("gru1", "running", None), ("neat1", "running", None))
            assert ViewChooser().m_choose(phases) == ViewChooser.NOTHING
            assert ViewChooser().m_choose([]) == ViewChooser.NOTHING
        except Exception:
            raise
        finally:
            pass
