"""A copied GRU is one with a mark."""

from tools.vad_training.champion_seeder import ChampionSeeder


class TestRoundPipeline:
    """What counts as a copy of a GRU."""

    def test_copied_status(self) -> None:
        """Only a finished translation that says so."""
        try:
            assert ChampionSeeder.s_IsCopied({"state": "finished", "copied": 0.0})
            assert not ChampionSeeder.s_IsCopied({"state": "finished"})
        except Exception:
            raise
        finally:
            pass
