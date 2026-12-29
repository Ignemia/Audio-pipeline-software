"""CalibrationSaver: how the wait for a measurement ends, and what becomes of its result."""

import importlib
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import pytest

from src.api import CalibrationSaver, CalibrationSaverConstants
from src.config import PipelineStateStoreService
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import CalibrationResult, NodeIds
from tests.support.manual_periodic_worker import ManualPeriodicWorker
from tests.support.refusing_settings_repository import RefusingSettingsRepository
from tests.support.scripted_calibratable import ScriptedCalibratable

calibration_saver = importlib.import_module("src.api.calibration_saver.calibration_saver")


class TestCalibrationSaver:
    """The background saver with its thread and the node driven by the test."""

    MEASURED_DB: float = -35.5

    @classmethod
    def c_Store(
        cls, folder: Path
    ) -> tuple[PipelineStateStoreService, RefusingSettingsRepository]:
        """A loaded settings store on a disk that can be filled up."""
        try:
            repo = RefusingSettingsRepository(folder)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            return store, repo
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Threshold(cls, store: PipelineStateStoreService, node_id: str) -> object:
        """The open threshold that the settings hold for this node."""
        try:
            nodes = store.m_get_document_snapshot().m_get_nodes()
            return nodes[node_id].m_get_params().get("thresh")
        except Exception:
            raise
        finally:
            pass

    def test_the_wait_ends_when_the_node_was_reset(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A node that neither measures nor has a result is not watched for ever."""
        try:
            workers = ManualPeriodicWorker.s_Install(monkeypatch, calibration_saver)
            store, _ = self.c_Store(tmp_path)
            saver, node = CalibrationSaver(store), ScriptedCalibratable()
            assert saver.m_watch(NodeIds.GATE, node).m_is_ok()
            worker = workers[0]
            for _ in range(CalibrationSaverConstants.IDLE_CHECKS * 2):
                worker.m_step()  # a long measurement is waited for
            assert worker.m_is_running
            before = store.m_get_state_dict()

            node.m_is_measuring = False  # reset: no result will come
            for _ in range(CalibrationSaverConstants.IDLE_CHECKS - 1):
                worker.m_step()
            assert worker.m_is_running  # the result may follow the end of the measurement
            worker.m_step()
            assert not worker.m_is_running
            assert store.m_get_state_dict() == before
        except Exception:
            raise
        finally:
            pass

    def test_a_result_that_cannot_be_saved_is_logged_and_kept(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The log says why, and the values are written once there is room again."""
        try:
            workers = ManualPeriodicWorker.s_Install(monkeypatch, calibration_saver)
            store, repo = self.c_Store(tmp_path)
            saver, node = CalibrationSaver(store), ScriptedCalibratable()
            errors: list[tuple[str, object]] = []

            def Keep_Error(
                message: str, _category: RuntimeEventCategory, /, **fields: object
            ) -> bool:
                """Note the message and its reason."""
                try:
                    errors.append((message, fields.get("reason")))
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(RuntimeLog, "s_Error", Keep_Error)
            assert saver.m_watch(NodeIds.GATE, node).m_is_ok()
            node.m_result = CalibrationResult({"thresh": self.MEASURED_DB})
            repo.m_is_full = True
            workers[0].m_step()
            assert not workers[0].m_is_running
            assert (CalibrationSaverConstants.MSG_NOT_SAVED, repo.REFUSAL) in errors
            assert self.c_Threshold(store, NodeIds.GATE) == self.MEASURED_DB

            repo.m_is_full = False
            assert store.m_flush_now().m_is_ok()
            reloaded, _ = self.c_Store(tmp_path)
            assert self.c_Threshold(reloaded, NodeIds.GATE) == self.MEASURED_DB
        except Exception:
            raise
        finally:
            pass

    def test_no_import_comes_between_taking_and_saving(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The measured value would be written over the imported one, which is live by then."""
        try:
            workers = ManualPeriodicWorker.s_Install(monkeypatch, calibration_saver)
            store, _ = self.c_Store(tmp_path)
            saver, node = CalibrationSaver(store), ScriptedCalibratable()
            hold, take = store.m_hold_changes, node.m_consume_calibration_result
            held: list[bool] = []  # one entry while the settings are held
            taken_while_held: list[bool] = []

            @contextmanager
            def Note_Hold() -> Generator[None]:
                """Hold the settings and remember it."""
                try:
                    with hold():
                        held.append(True)
                        yield
                except Exception:
                    raise
                finally:
                    held.clear()

            def Note_Take() -> CalibrationResult | None:
                """Take the result and note whether an import could come now."""
                try:
                    taken_while_held.append(bool(held))
                    return take()
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(store, "m_hold_changes", Note_Hold)
            monkeypatch.setattr(node, "m_consume_calibration_result", Note_Take)
            node.m_result = CalibrationResult({"thresh": self.MEASURED_DB})
            assert saver.m_watch(NodeIds.GATE, node).m_is_ok()
            workers[0].m_step()
            assert taken_while_held == [True]
            assert self.c_Threshold(store, NodeIds.GATE) == self.MEASURED_DB
        except Exception:
            raise
        finally:
            pass

    def test_a_second_calibration_takes_over_the_watch(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The newer measurement is saved, and it gets the whole time to end."""
        try:
            workers = ManualPeriodicWorker.s_Install(monkeypatch, calibration_saver)
            store, _ = self.c_Store(tmp_path)
            saver = CalibrationSaver(store)
            first, second = ScriptedCalibratable(), ScriptedCalibratable()
            assert saver.m_watch(NodeIds.GATE, first).m_is_ok()
            first.m_is_measuring = False
            for _ in range(CalibrationSaverConstants.IDLE_CHECKS - 1):
                workers[0].m_step()  # one check before the watch of the first would end
            second.m_is_measuring = False
            assert saver.m_watch(NodeIds.GATE, second).m_is_ok()
            for _ in range(CalibrationSaverConstants.IDLE_CHECKS - 1):
                workers[0].m_step()
            assert workers[0].m_is_running and len(workers) == 1

            first.m_result = CalibrationResult({"thresh": -60.0})
            second.m_result = CalibrationResult({"thresh": self.MEASURED_DB})
            workers[0].m_step()
            assert not workers[0].m_is_running
            assert self.c_Threshold(store, NodeIds.GATE) == self.MEASURED_DB
        except Exception:
            raise
        finally:
            pass
