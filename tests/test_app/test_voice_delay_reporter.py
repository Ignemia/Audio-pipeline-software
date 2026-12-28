"""The total delay of the voice, from the microphone to the virtual input."""

from pathlib import Path
from unittest.mock import create_autospec, patch

import pytest

from src.app import ChainDelayReporter, VoiceDelayReporter
from src.audio import AudioEngineConfig, AudioEngineService, MonitorOutputTarget
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from src.visualizer import (
    ITelemetryPacketSource,
    PipelineTelemetryPacket,
    TelemetryCollectorService,
)
from tests.support.master_output_engine_stack import MasterOutputEngineStack

BLOCK_MS: float = 128 * 1000 / 48000
FILTERS_MS: float = 60.0


class TestVoiceDelayReporter:
    """Every part of the way is counted once."""

    @staticmethod
    def c_Total(
        engine: AudioEngineService, telemetry: ITelemetryPacketSource | None = None
    ) -> float:
        """Return the reported delay; the engine's own telemetry holds no packet here."""
        try:
            chain = create_autospec(ChainDelayReporter, instance=True)
            chain.m_get_delay_ms.return_value = ServiceResult.s_Ok(FILTERS_MS)
            source = engine.m_telemetry if telemetry is None else telemetry
            total_ms = VoiceDelayReporter(chain, engine, source).m_get_total_ms().m_get_data()
            assert total_ms is not None
            return total_ms
        except Exception:
            raise
        finally:
            pass

    def test_an_unknown_part_is_an_error_not_a_smaller_sum(self) -> None:
        """A sum without the filters would be typed into OBS, so none is given; one log line."""
        try:
            chain = create_autospec(ChainDelayReporter, instance=True)
            chain.m_get_delay_ms.return_value = ServiceResult.s_Err("broken plan")
            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            reporter = VoiceDelayReporter(chain, engine, telemetry)
            with patch.object(RuntimeLog, "s_Error") as logged:
                assert not reporter.m_get_total_ms().m_is_ok()
                assert not reporter.m_get_total_ms().m_is_ok()
            logged.assert_called_once()
        except Exception:
            raise
        finally:
            pass

    def test_every_part_is_counted(self, tmp_path: Path) -> None:
        """Block or device, filters, waiting sound and output device; nothing while stopped."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            engine = stack.m_engine
            master = engine.m_output_bus.m_get_master()
            microphone = stack.m_factory.m_last_stream
            assert microphone is not None
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            assert self.c_Total(engine) == pytest.approx(BLOCK_MS + FILTERS_MS + fill_ms, abs=0.2)

            microphone.m_latency_ms = 25.0
            assert self.c_Total(engine) == pytest.approx(25.0 + FILTERS_MS + fill_ms, abs=0.2)

            assert master.m_close()
            assert self.c_Total(engine) == pytest.approx(25.0 + FILTERS_MS, abs=0.2)

            assert engine.m_stop().m_is_ok()
            assert self.c_Total(engine) == 0.0
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_the_computing_time_counts(self, tmp_path: Path) -> None:
        """The newest packet's computing time is added in ms; without a packet it is 0."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            assert stack.m_engine.m_telemetry.m_pop_latest().m_is_err()
            without_packet = self.c_Total(stack.m_engine)
            assert without_packet > 0.0

            packet = create_autospec(PipelineTelemetryPacket, instance=True)
            packet.m_get_total_dsp_us.return_value = 4000.0
            telemetry = create_autospec(ITelemetryPacketSource, instance=True)
            telemetry.m_pop_latest.return_value = ServiceResult.s_Ok(packet)
            assert self.c_Total(stack.m_engine, telemetry) == pytest.approx(
                without_packet + 4.0, abs=0.01
            )
        except Exception:
            raise
        finally:
            stack.m_close()

    @pytest.mark.parametrize("microphone_rate", [16000, 96000])
    def test_a_block_lasts_as_long_as_the_microphone_takes(
        self, tmp_path: Path, microphone_rate: int
    ) -> None:
        """The block is timed at the microphone's rate, not at the engine's 48 kHz."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            engine = stack.m_engine
            config = AudioEngineConfig(input_device_index=1, input_sample_rate=microphone_rate)
            assert engine.m_reconfigure(config).m_is_ok()
            master = engine.m_output_bus.m_get_master()
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            block_ms = stack.BLOCK * 1000 / microphone_rate
            assert self.c_Total(engine) == pytest.approx(block_ms + FILTERS_MS + fill_ms, abs=0.2)
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_the_output_device_counts(self, tmp_path: Path) -> None:
        """The delay the virtual input reports is part of the total."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            master = stack.m_engine.m_output_bus.m_get_master()
            before = self.c_Total(stack.m_engine)
            assert master.m_open(7, "Cable", stack.RATE, stack.BLOCK).m_is_ok()
            opened = stack.m_factory.m_last_output_stream
            assert opened is not None
            opened.m_latency_ms = 12.0
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            assert self.c_Total(stack.m_engine) == pytest.approx(
                BLOCK_MS + FILTERS_MS + fill_ms + 12.0, abs=0.2
            )
            assert before < self.c_Total(stack.m_engine)
        except Exception:
            raise
        finally:
            stack.m_close()
