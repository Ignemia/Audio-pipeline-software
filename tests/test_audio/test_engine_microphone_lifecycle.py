"""The engine starts, stops and closes the microphone it opened (TESTS-AUDIO-01)."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.audio import AudioEngineConfig, AudioEngineStatus, ReconfigureOutcome
from tests.support.engine_stack import EngineStack

OTHER_MIC_INDEX = 2


class TestEngineMicrophoneLifecycle:
    """The fake microphone delivers sound only while it runs, so a missing call is noticed."""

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

    @staticmethod
    def c_IsHeard(stack: EngineStack) -> bool:
        """Speak one block into the newest microphone; True when the engine processed it."""
        try:
            engine = stack.m_engine
            before = engine.m_get_blocks_processed()
            if not stack.m_stream().m_inject_samples(stack.m_block(0)):
                return False
            return stack.m_wait_until(lambda: engine.m_get_blocks_processed() > before)
        except Exception:
            raise
        finally:
            pass

    def test_the_microphone_runs_from_start_to_stop(self, stack: EngineStack) -> None:
        """Running after the start, and stopped and closed after the stop."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            microphone = stack.m_stream()
            assert microphone.m_is_active()
            assert self.c_IsHeard(stack)

            assert stack.m_engine.m_stop().m_is_ok()
            assert not microphone.m_is_active()
            assert microphone.m_closed
        except Exception:
            raise
        finally:
            pass

    def test_a_change_closes_the_old_microphone_and_runs_the_new_one(
        self, stack: EngineStack
    ) -> None:
        """The old one is not left open beside the new one, where it would block other apps."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            changed = stack.m_engine.m_reconfigure(AudioEngineConfig(OTHER_MIC_INDEX))
            assert changed.m_get_data() == ReconfigureOutcome.APPLIED

            old, new = stack.m_factory.m_input_streams
            assert old.m_closed and not old.m_is_active()
            assert new.m_is_active() and not new.m_closed
            assert self.c_IsHeard(stack)
        except Exception:
            raise
        finally:
            pass

    def test_a_new_microphone_that_does_not_start_brings_the_old_one_back(
        self, stack: EngineStack
    ) -> None:
        """It opens, but another app holds it: the voice goes on with the microphone of before."""
        try:
            assert stack.m_engine.m_start().m_is_ok()
            stack.m_factory.m_refuse_start_indices.add(OTHER_MIC_INDEX)
            changed = stack.m_engine.m_reconfigure(AudioEngineConfig(OTHER_MIC_INDEX))
            assert changed.m_get_data() == ReconfigureOutcome.ROLLED_BACK

            first, refused, again = stack.m_factory.m_input_streams
            assert first.m_closed and refused.m_closed
            assert again.m_is_active()
            assert stack.m_engine.m_get_status() == AudioEngineStatus.RUNNING
            assert stack.m_engine.m_get_config().m_get_input_device_index() == 1
            assert self.c_IsHeard(stack)
        except Exception:
            raise
        finally:
            pass
