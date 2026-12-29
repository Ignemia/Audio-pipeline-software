"""Another monitor is switched while the engine runs: the sent voice does not notice."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from src.audio import HardwareOutputStreamService, MonitorOutputTarget
from src.dsp_core import NodeIds
from src.dsp_graph import AuditionSelection
from tests.support.bypass_probe import BypassProbe
from tests.support.master_output_engine_stack import MasterOutputEngineStack
from tests.support.tone_generator import ToneGenerator

BLOCKS = 40
SWITCH_AT_BLOCK = 20
BROWSER, HARDWARE = MonitorOutputTarget.BROWSER_PAGE, MonitorOutputTarget.HARDWARE_DEVICE


class TestMonitorSwitchKeepsTheSentVoice:
    """XRT-18: only the monitor is switched; microphone, filters and recording go on."""

    @staticmethod
    def c_SendVoice(
        stack: MasterOutputEngineStack,
        monkeypatch: pytest.MonkeyPatch,
        start: MonitorOutputTarget,
        new_monitor: tuple[MonitorOutputTarget, bool] | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Play a tone, change the monitor in the middle; return what was sent and heard."""
        try:
            bus = stack.m_engine.m_get_output_bus()
            queues: dict[int, list[np.ndarray]] = {
                id(bus.m_get_master()): [], id(bus.m_get_monitor()): []
            }

            def note_block(sink: HardwareOutputStreamService, block: np.ndarray) -> int:
                """Keep the block that the device would get."""
                try:
                    queues[id(sink)].append(block.copy())
                    return block.size
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(HardwareOutputStreamService, "m_push_block", note_block)
            tone = ToneGenerator.s_Sine(150.0, BLOCKS * stack.BLOCK, stack.RATE, 0.7)
            for index, block in enumerate(tone.astype(np.float32).reshape(-1, stack.BLOCK)):
                if index == SWITCH_AT_BLOCK and new_monitor is not None:
                    config = stack.m_engine.m_get_config()
                    assert config.m_monitor_target == start
                    target, is_on = new_monitor
                    changed = replace(
                        config, m_monitor_target=target, m_monitor_enabled=is_on
                    )
                    assert stack.m_engine.m_reconfigure_saved(changed).m_is_ok()
                    assert stack.m_engine.m_get_config() == changed
                assert stack.m_feed_block(block)
            heard = queues[id(bus.m_get_monitor())]
            return np.concatenate(queues[id(bus.m_get_master())]), np.array(heard).reshape(-1)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("start", "new_monitor", "heard_blocks"),
        [
            (BROWSER, (HARDWARE, True), slice(SWITCH_AT_BLOCK, BLOCKS)),
            (HARDWARE, (BROWSER, True), slice(0, SWITCH_AT_BLOCK)),
            (HARDWARE, (HARDWARE, False), slice(0, SWITCH_AT_BLOCK)),
        ],
    )
    def test_the_sent_sound_is_the_same_as_without_the_switch(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        start: MonitorOutputTarget,
        new_monitor: tuple[MonitorOutputTarget, bool],
        heard_blocks: slice,
    ) -> None:
        """Sample by sample: no gap, no click, no filter that starts anew."""
        sent: list[np.ndarray] = []
        try:
            for switched_to in (None, new_monitor):
                stack = MasterOutputEngineStack(
                    tmp_path, start, (BypassProbe.s_Node(NodeIds.HPF, {}),)
                )
                try:
                    microphone = stack.m_factory.m_last_stream
                    assert stack.m_recorder.m_start_recording(AuditionSelection()).m_is_ok()
                    voice, heard = self.c_SendVoice(stack, monkeypatch, start, switched_to)
                    sent.append(voice)
                    assert stack.m_factory.m_last_stream is microphone
                    take = stack.m_recorder.m_stop_recording().m_get_data()
                    assert take is not None
                    assert take.m_notice == ""
                    if switched_to is not None:
                        blocks = voice.reshape(-1, stack.BLOCK)[heard_blocks]
                        np.testing.assert_array_equal(heard, blocks.reshape(-1))
                finally:
                    stack.m_close()
            assert np.max(np.abs(sent[0])) > 0.1
            np.testing.assert_array_equal(sent[1], sent[0])
        except Exception:
            raise
        finally:
            pass
