"""A start that fails leaves nothing behind, and the next start works (TESTS-AUDIO-03)."""

import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineStatus,
    ReconfigureOutcome,
)
from src.dsp_graph import AudioPipelineService
from tests.support.engine_stack import EngineStack
from tests.support.mock_managed_stream import MockManagedStream

MIC_INDEX = 1
OTHER_MIC_INDEX = 2
BAD_RATE = 1


class TestEngineFailedStarts:
    """Refused, crashing and repeated starts."""

    @pytest.fixture(name="stack")
    def m_stack(self, tmp_path: Path) -> Iterator[EngineStack]:
        """Return an engine with fake devices that is stopped after every test."""
        stack = EngineStack(tmp_path)
        try:
            yield stack
        except Exception:
            raise
        finally:
            stack.m_engine.m_stop()

    @pytest.mark.parametrize(
        ("owner", "step"),
        [(AudioPipelineService, "m_start_async_workers"), (MockManagedStream, "m_start")],
        ids=["before_the_worker_runs", "after_the_worker_runs"],
    )
    def test_a_start_that_crashes_leaves_no_worker_and_no_open_microphone(
        self,
        stack: EngineStack,
        monkeypatch: pytest.MonkeyPatch,
        logged_failures: list[str],
        owner: type,
        step: str,
    ) -> None:
        """The reason is only in the log; the microphone is free for the next start."""
        try:

            def crash(_self: object) -> bool:
                """Fail as a driver or a filter worker that cannot be started."""
                raise OSError("driver crashed")

            threads_before = set(threading.enumerate())
            with monkeypatch.context() as patch:
                patch.setattr(owner, step, crash)
                started = stack.m_engine.m_start()

            assert started.m_is_err() and "driver crashed" not in started.m_get_message()
            assert started.m_get_message().startswith(AudioEngineConstants.MSG_STREAM_START_FAILED)
            assert any("driver crashed" in entry for entry in logged_failures)
            assert stack.m_engine.m_get_status() == AudioEngineStatus.ERROR
            assert stack.m_engine.m_worker_thread is None
            assert set(threading.enumerate()) <= threads_before
            assert stack.m_stream().m_closed

            assert stack.m_engine.m_start().m_is_ok()
            assert stack.m_stream().m_is_active()
        except Exception:
            raise
        finally:
            pass

    def test_a_second_start_changes_nothing(self, stack: EngineStack) -> None:
        """No second worker and no second stream on the same microphone."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            worker = stack.m_engine.m_worker_thread
            again = stack.m_engine.m_start()
            assert again.m_is_ok()
            assert again.m_get_message() == AudioEngineConstants.MSG_ALREADY_RUNNING
            assert stack.m_engine.m_worker_thread is worker
            assert stack.m_factory.m_open_count == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("config", "message"),
        [
            (
                AudioEngineConfig(MIC_INDEX, BAD_RATE, 48000),
                AudioEngineConstants.MSG_SAMPLE_RATE_BOUNDS,
            ),
            (
                AudioEngineConfig(MIC_INDEX, m_input_sample_rate=BAD_RATE),
                AudioEngineConstants.MSG_INPUT_RATE_BOUNDS,
            ),
        ],
    )
    def test_a_change_to_an_impossible_rate_is_refused_while_the_voice_runs(
        self, stack: EngineStack, config: AudioEngineConfig, message: str
    ) -> None:
        """The message names the rate, and the open microphone is not touched."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            changed = stack.m_engine.m_reconfigure(config)
            assert changed.m_get_data() == ReconfigureOutcome.REFUSED
            assert changed.m_get_message() == message.format(sample_rate=BAD_RATE)
            assert stack.m_factory.m_open_count == 1
            assert stack.m_stream().m_is_active() and stack.m_engine.m_is_running()
        except Exception:
            raise
        finally:
            pass

    def test_a_change_without_a_way_back_leaves_no_worker(self, stack: EngineStack) -> None:
        """Neither microphone opens: the engine waits for one, and reopening it later works."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            stack.m_factory.m_fail_device_indices.update((MIC_INDEX, OTHER_MIC_INDEX))
            changed = stack.m_engine.m_reconfigure(AudioEngineConfig(OTHER_MIC_INDEX))

            assert changed.m_get_data() == ReconfigureOutcome.STOPPED
            assert str(OTHER_MIC_INDEX) in changed.m_get_message()  # why the wanted one failed
            assert stack.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert stack.m_engine.m_worker_thread is None
            assert stack.m_stream().m_closed

            stack.m_factory.m_fail_device_indices.clear()
            assert stack.m_engine.m_start().m_is_err()  # XTHREAD-01: only when it was found again
            assert stack.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert stack.m_engine.m_reopen_input(stack.m_engine.m_get_config()).m_is_ok()
            assert stack.m_engine.m_get_config().m_input_device_index == MIC_INDEX
            assert stack.m_stream().m_is_active()
        except Exception:
            raise
        finally:
            pass
