"""EvolutionRunStore: what the monitor shows for waiting, running and finished runs."""

import json
from pathlib import Path

from tools.vad_training.evolution_run_store import EvolutionRunStore


class TestEvolutionRunStore:
    """The window only reads what trainers write."""

    def test_progress_of_each_kind_of_run(self, tmp_path: Path) -> None:
        """A generation count against its target, a gradient run, and one not started yet."""
        try:
            neat_run = tmp_path / "neat_seed0"
            gradient_run = tmp_path / "gru_seed0"
            neat_run.mkdir()
            gradient_run.mkdir()
            records = [{"generation": float(n), "best_dev_loss": 1.0 - n / 100} for n in range(50)]
            lines = "\n".join(json.dumps(record) for record in records)
            (neat_run / "history.jsonl").write_text(lines + "\n{half", encoding="utf-8")
            done = {"step": 300.0, "best_dev_loss": 0.5, "dev_auc": 0.9}
            (gradient_run / "history.jsonl").write_text(json.dumps(done), encoding="utf-8")
            phases = {"phases": [{"name": "Main", "runs": [
                {"name": "neat_seed0", "generations": 200},
                {"name": "gru_seed0", "steps": 300},
                {"name": "neat_seed1", "generations": 200},
            ]}]}
            (tmp_path / "phases.json").write_text(json.dumps(phases), encoding="utf-8")
            name, rows = EvolutionRunStore(tmp_path).m_read_phases()[0]
            assert name == "Main"
            assert (rows[0]["at"], rows[0]["state"], rows[0]["progress"]) == (
                "gen 50 / 200", "running", 0.25,
            )
            assert (rows[1]["state"], rows[1]["progress"], rows[1]["auc"]) == ("done", 1.0, 0.9)
            assert (rows[2]["state"], rows[2]["progress"]) == ("waiting", 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_without_a_phase_file_every_run_is_listed(self, tmp_path: Path) -> None:
        """Folders with a history show up; an empty root shows one empty phase."""
        try:
            assert EvolutionRunStore(tmp_path).m_read_phases() == [("Runs", [])]
            (tmp_path / "a").mkdir()
            (tmp_path / "a" / "history.jsonl").write_text(
                json.dumps({"generation": 3.0, "best_dev_loss": 0.7}), encoding="utf-8"
            )
            rows = EvolutionRunStore(tmp_path).m_read_phases()[0][1]
            assert [(row["name"], row["at"]) for row in rows] == [("a", "gen 4")]
        except Exception:
            raise
        finally:
            pass

    def test_model_of_a_run_is_drawable(self, tmp_path: Path) -> None:
        """A model file gives layers, links and its speech ranking; no file gives None."""
        try:
            store = EvolutionRunStore(tmp_path)
            assert store.m_read_model(tmp_path) is None
            network = {"mean": [0.0] * 16, "layers": [0] * 11, "links": [[0, 3, 1.5]],
                       "leak": [1.0] * 11, "outputs": 11}
            document = {"metadata": {"kind": "neat", "dev_auc": "0.84"},
                        "networks": {"main": network}}
            (tmp_path / "best_model.json").write_text(json.dumps(document), encoding="utf-8")
            model = store.m_read_model(tmp_path)
            assert model is not None
            assert (model["inputs"], model["outputs"], model["dev_auc"]) == (16, 11, 0.84)
            assert model["links"] == [[0, 3, 1.5]]
        except Exception:
            raise
        finally:
            pass
