"""EvolutionRunFolder: trainer and window use the same files at the same time."""

import threading
import time
from pathlib import Path

from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class TestEvolutionRunFolder:
    """Nothing is lost, doubled or read half-written."""

    def test_busy_status_and_commands(self, tmp_path: Path) -> None:
        """A reader hammering the files never sees gaps, and every command arrives once."""
        try:
            trainer, window = EvolutionRunFolder(tmp_path), EvolutionRunFolder(tmp_path)
            trainer.m_write_status(state="running", kept="yes")
            stop, bad = threading.Event(), []

            def Hammer() -> bool:
                """Read the status several hundred times a second."""
                while not stop.is_set():
                    if window.m_read_status().get("kept") != "yes":
                        bad.append("gap")
                    time.sleep(0.003)
                return True

            readers = [threading.Thread(target=Hammer, daemon=True) for _ in range(3)]
            for reader in readers:
                reader.start()
            taken = []
            for number in range(200):
                assert window.m_send_command("child", number)
                assert trainer.m_write_status(generation=number)
                taken += trainer.m_take_commands()
            stop.set()
            for reader in readers:
                reader.join(5)
            assert not bad and taken == [("child", number) for number in range(200)]
            assert window.m_read_status()["generation"] == 199
        except Exception:
            raise
        finally:
            pass
