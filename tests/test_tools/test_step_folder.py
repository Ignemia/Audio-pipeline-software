"""Every training draws random numbers of its own and keeps them while it goes on."""

from pathlib import Path

from tools.vad_training.step_folder import StepFolder


class TestStepFolder:
    """The folder of one training of a program."""

    def test_no_two_trainings_share_a_seed(self, tmp_path: Path) -> None:
        """Other sounds and other starts from nothing begin otherwise; one going on as before."""
        try:
            steps = [StepFolder.s_Of(tmp_path / start / "round1", sound, 1)
                     for start in ("first", "anew") for sound in ("speech", "whisper")]
            seeds = [step.m_seed() for step in steps]
            assert len(set(seeds)) == len(steps), "the same names, other networks"
            assert all(0 <= seed < StepFolder.SEED_RANGE for seed in seeds)
            assert [StepFolder(step.m_path).m_seed() for step in steps] == seeds, "it is kept"
            (steps[0].m_path / StepFolder.SEED).unlink()
            assert steps[0].m_seed() != seeds[0]
        except Exception:
            raise
        finally:
            pass
