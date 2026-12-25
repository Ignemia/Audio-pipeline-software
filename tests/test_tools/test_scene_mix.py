"""What a network trains with, and what is kept of a training."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.mix_table import MixTable
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestSceneMix:
    """Made-up scenes, on the processor."""

    @staticmethod
    def c_Labels() -> np.ndarray:
        """100 scenes: 40 noise, 30 speech, 20 whisper, 10 singing; voices begin later."""
        try:
            labels = np.zeros((100, 6), dtype=np.int8)
            labels[40:70, 3:], labels[70:90, 2:], labels[90:, 5:] = 1, 2, 3
            return labels
        except Exception:
            raise
        finally:
            pass

    def test_picks_the_shares(self) -> None:
        """Exact shares, the same ones every time; rare kinds are used several times."""
        try:
            labels = self.c_Labels()
            assert SceneMix().m_pick(labels) is None
            mix = SceneMix(10.0, 0.0, 30.0, 60.0, m_scenes=200)
            picked, again = mix.m_pick(labels), mix.m_pick(labels)
            assert picked is not None and again is not None and np.array_equal(picked, again)
            kinds = np.bincount(SceneMix.s_Kinds(labels[picked]), minlength=4)
            assert kinds.tolist() == [20, 0, 60, 120]
            assert np.bincount(picked)[90:].tolist() == [12] * 10, "spread evenly"
            with pytest.raises(ValueError, match="no scenes with singing"):
                SceneMix(0.0, 0.0, 0.0, 100.0).m_pick(labels[:90])
            assert SceneMix.s_FromDict(mix.m_to_dict()) == mix
            for wrong in ({"noise": 50.0}, {"noise": 120.0}, {"scenes": 5}):
                with pytest.raises(ValueError):
                    SceneMix.s_FromDict(wrong)
            assert MixTable.s_Read(["25", "25", "25", "25,0", "all"]) == (
                SceneMix(25.0, 25.0, 25.0, 25.0))
            with pytest.raises(ValueError, match="not 75 %"):
                MixTable.s_Read(["25", "25", "25", "", ""])
        except Exception:
            raise
        finally:
            pass

    def test_store_uses_it_only_for_training(self, tmp_path: Path) -> None:
        """The scenes that judge a network stay the same."""
        try:
            def Read(store: FormantFeatureStore, split: str) -> tuple[np.ndarray, ...]:
                """Return sound, labels and bands."""
                data = store.m_get(split).m_get_data()
                assert data is not None
                return data

            features = Rounds.c_Scenes(tmp_path)
            whole = FormantFeatureStore(features)
            labels = Read(whole, "train")[1]
            assert len(labels) == 16
            kind = int(SceneMix.s_Kinds(labels)[0])
            shares = [100.0 * (place == kind) for place in range(4)]
            store = FormantFeatureStore(features, mix=SceneMix(*shares, m_scenes=100))
            sound, heard, bands = Read(store, "train")
            assert len(sound) == len(heard) == len(bands) == 100
            assert set(SceneMix.s_Kinds(heard)) == {kind}
            assert np.array_equal(Read(store, "dev")[1], Read(whole, "dev")[1])
        except Exception:
            raise
        finally:
            pass

    def test_settings_file(self, tmp_path: Path) -> None:
        """Numbers of the other window are taken once; a damaged file is a new one."""
        try:
            root = tmp_path / "specialists"
            settings = StudioSettings(root)
            assert not settings.m_take_methods(tmp_path) and not root.exists()
            (tmp_path / "settings.json").write_text("{}", encoding="utf-8")
            assert settings.m_take_methods(tmp_path) and not settings.m_take_methods(tmp_path)
            mix = SceneMix(25.0, 25.0, 25.0, 25.0)
            assert settings.m_set_mix("speech", mix) and settings.m_set(StudioSettings.KEEP, False)
            again = StudioSettings(root)
            assert again.m_mix("speech") == mix and again.m_mix("noise") == SceneMix()
            run = root / "run"
            run.mkdir()
            assert not again.m_mark(run) and not (run / PopulationLog.KEEP_ALL).exists()
            (root / StudioSettings.FILE).write_text("[", encoding="utf-8")
            assert StudioSettings(root).m_mark(run) and (run / PopulationLog.KEEP_ALL).is_file()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", [M.NEAT, M.GRU])
    def test_every_network_is_kept(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: M
    ) -> None:
        """With the switch on, whole generations stay; GRUs leave drawings."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            program = TrainingProgram("real").m_add({"singing": ProgramStep(method, 0.2)})
            home = StepFolder.s_Of(special.m_plan(program), "singing", 1)
            home.m_order(program.m_rows[0]["singing"])
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            if method == M.GRU:
                from tools.vad_training.candidate_log import CandidateLog

                kept: list[Any] = CandidateLog(home.m_path).m_read()
                assert len({one["generation"] for one in kept}) >= 1 and all(
                    one["links"] and one["error"] > 0.0 for one in kept)
                return
            files = sorted((home.m_path / PopulationLog.FOLDER).glob("*.npz"))
            assert len(files) >= 3, "enough generations to have been thinned"
            for path in files:
                with np.load(path) as page:
                    assert (page["node_count"] > 0).all(), path.name
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
