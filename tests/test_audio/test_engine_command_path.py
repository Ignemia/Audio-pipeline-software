"""Engine single-writer command path tests (Task 12-002B Part 3a)."""

import threading
import time
from pathlib import Path

from src.audio import AudioEngineConstants
from src.dsp_core import ServiceResult
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.engine_stack import EngineStack


class TestEngineCommandPath:
    """Node mutations run on the DSP worker between blocks; stopped engines run them inline."""

    def test_commands_run_on_the_worker_thread_and_never_overlap_a_block(
        self, tmp_path: Path
    ) -> None:
        """Verify queued commands execute exclusively on worker thread between blocks."""
        try:
            stack = EngineStack(tmp_path)
            assert stack.m_engine.m_start().m_is_ok()
            stop = threading.Event()

            def feeder() -> bool:
                """Feed audio blocks until stop event is set."""
                try:
                    idx = 0
                    while not stop.is_set():
                        stack.m_stream().m_inject_samples(stack.m_block(idx))
                        idx += 1
                        time.sleep(EngineCommandTestConstants.FEED_SLEEP_S)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            feed_thread = threading.Thread(target=feeder, daemon=True)
            observed: list[tuple[str, bool]] = []
            try:
                feed_thread.start()
                assert stack.m_wait_until(lambda: stack.m_engine.m_get_blocks_processed() > 5)
                before = stack.m_engine.m_get_blocks_processed()
                for _ in range(EngineCommandTestConstants.COMMANDS):
                    res = stack.m_engine.m_get_command_executor().m_execute(
                        lambda: ServiceResult.s_Ok(
                            (threading.current_thread().name, stack.m_probe.m_inside)
                        ),
                        EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                    )
                    data = res.m_get_data()
                    assert res.m_is_ok() and data is not None
                    observed.append(data)
                assert stack.m_engine.m_get_blocks_processed() > before
            finally:
                stop.set()
                feed_thread.join(timeout=EngineCommandTestConstants.WAIT_S)
                assert stack.m_engine.m_stop().m_is_ok()

            assert len(observed) == EngineCommandTestConstants.COMMANDS
            assert {name for name, _ in observed} == {AudioEngineConstants.WORKER_THREAD_NAME}
            assert [inside for _, inside in observed] == [
                False
            ] * EngineCommandTestConstants.COMMANDS
        except Exception:
            raise
        finally:
            pass

    def test_commands_run_while_no_audio_arrives(self, tmp_path: Path) -> None:
        """Verify worker drains commands promptly even without incoming audio blocks."""
        try:
            stack = EngineStack(tmp_path)
            assert stack.m_engine.m_start().m_is_ok()
            try:
                res = stack.m_engine.m_get_command_executor().m_execute(
                    lambda: ServiceResult.s_Ok(threading.current_thread().name),
                    EngineCommandTestConstants.COMMAND_TIMEOUT_S,
                )
                assert res.m_get_data() == AudioEngineConstants.WORKER_THREAD_NAME
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_commands_run_inline_before_start_and_after_stop(self, tmp_path: Path) -> None:
        """Verify inline fallback executes before engine start and after engine stop."""
        try:
            stack = EngineStack(tmp_path)
            executor = stack.m_engine.m_get_command_executor()

            def caller_thread() -> str:
                """Execute no-op command returning executing thread name."""
                try:
                    res = executor.m_execute(
                        lambda: ServiceResult.s_Ok(threading.current_thread().name)
                    )
                    data = res.m_get_data()
                    assert data is not None
                    return data
                except Exception:
                    raise
                finally:
                    pass

            me = threading.current_thread().name
            assert caller_thread() == me
            assert stack.m_engine.m_start().m_is_ok()
            assert caller_thread() == AudioEngineConstants.WORKER_THREAD_NAME
            assert stack.m_engine.m_stop().m_is_ok()
            assert caller_thread() == me
        except Exception:
            raise
        finally:
            pass
