"""The command that trains the normal rounds without a window."""

from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.formant_training_cli import FormantTrainingCli
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat


class TestQueueCommand:
    """Nothing trains: the queue itself is replaced."""

    def test_never_beside_the_specialists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Refused while they train; afterwards an old order to stop does not count."""
        try:
            started: list[dict[str, int]] = []

            def Run(_: Any, slots: dict[str, int], until: str = "") -> int:
                """Remember the start."""
                assert until == "-1:00"
                started.append(slots)
                return 0

            monkeypatch.setattr(TrainingRunQueue, "m_run", Run)
            others = tmp_path / TrainingRunQueue.SPECIALISTS
            others.mkdir()
            (tmp_path / TrainingRunQueue.STOP_FILE).write_text("stop", encoding="utf-8")
            args = FormantTrainingCli.c_Parser().parse_args([
                "queue", "--run", str(tmp_path), "--data", str(tmp_path),
                "--slots", "neat=1,gru=1,hybrid=0", "--until=-1:00"])
            Queue_Beat(others / TrainingRunQueue.STATE_FILE)
            assert FormantTrainingCli.c_Queue(args) == 1 and not started
            assert FormantTrainingCli.BUSY in capsys.readouterr().out
            assert (tmp_path / TrainingRunQueue.STOP_FILE).is_file()
            (others / TrainingRunQueue.STATE_FILE).unlink()
            assert FormantTrainingCli.c_Queue(args) == 0
            assert started == [{"neat": 1, "gru": 1, "hybrid": 0}]
            assert not (tmp_path / TrainingRunQueue.STOP_FILE).exists()
        except Exception:
            raise
        finally:
            pass
