"""The total delay of the voice, from the microphone to the virtual input."""

from functools import partial
from pathlib import Path
from unittest.mock import create_autospec, patch

import pytest

from src.app import NodeDelayEstimate, NodeDelayEstimator, VoiceDelayReporter
from src.audio import AudioEngineConfig, AudioEngineService, MonitorOutputTarget
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.visualizer import (
    ITelemetryPacketSource,
    PipelineTelemetryPacket,
    TelemetryCollectorService,
)
from tests.support.master_output_engine_stack import MasterOutputEngineStack

BLOCK_MS: float = 128 * 1000 / 48000
FILTERS_MS: float = 60.0


def Estimate_Filters(
    computing_ms: float | None, own_ms: float = FILTERS_MS
) -> ServiceResult[tuple[NodeDelayEstimate, ...]]:
    """Stand in for the estimator: three nodes, and the middle one holds the voice back."""
    try:
        is_measured = computing_ms is not None
        return ServiceResult.s_Ok(
            (
                NodeDelayEstimate("input", 0.0, 0.0, 0.0, is_measured),
                NodeDelayEstimate("filter", own_ms, 0.0, computing_ms or 0.0, is_measured),
                NodeDelayEstimate("output", 0.0, 0.0, 0.0, is_measured),
            )
        )
    except Exception:
        raise
    finally:
        pass


class TestVoiceDelayReporter:
    """Every part of the way is counted once."""

    @staticmethod
    def c_Total(
        stack: MasterOutputEngineStack, telemetry: ITelemetryPacketSource | None = None
    ) -> float:
        """Return the reported delay; the stack's own telemetry holds no packet here."""
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.side_effect = Estimate_Filters
            source = stack.m_telemetry if telemetry is None else telemetry
            reporter = VoiceDelayReporter(estimator, stack.m_engine, source)
            rows = reporter.m_get_rows().m_get_data()
            assert rows is not None
            return VoiceDelayReporter.s_SumMs(rows)
        except Exception:
            raise
        finally:
            pass

    def test_an_unknown_part_is_an_error_not_a_smaller_sum(self) -> None:
        """A sum without the filters would be typed into OBS, so none is given; one log line."""
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.return_value = ServiceResult.s_Err("broken plan")
            engine = create_autospec(AudioEngineService, instance=True)
            engine.m_is_running.return_value = True
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            reporter = VoiceDelayReporter(estimator, engine, telemetry)
            with patch.object(RuntimeLog, "s_Error") as logged:
                assert not reporter.m_get_rows().m_is_ok()
                assert not reporter.m_get_rows().m_is_ok()
            logged.assert_called_once()
        except Exception:
            raise
        finally:
            pass

    def test_failure_logs_again_after_recovery(self) -> None:
        """A successful read resets __m_has_failed so a later failure logs again."""
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            engine = create_autospec(AudioEngineService, instance=True)
            telemetry = create_autospec(TelemetryCollectorService, instance=True)
            reporter = VoiceDelayReporter(estimator, engine, telemetry)
            with patch.object(RuntimeLog, "s_Error") as logged:
                engine.m_is_running.return_value = True
                estimator.m_estimate.return_value = ServiceResult.s_Err("broken plan")
                assert reporter.m_get_rows().m_is_err()
                assert reporter.m_get_rows().m_is_err()
                assert logged.call_count == 1

                # A successful read resets the failure latch
                estimator.m_estimate.return_value = ServiceResult.s_Ok(())
                engine.m_is_running.return_value = False
                assert reporter.m_get_rows().m_is_ok()

                # Subsequent failure logs again
                estimator.m_estimate.return_value = ServiceResult.s_Err("broken plan")
                engine.m_is_running.return_value = True
                assert reporter.m_get_rows().m_is_err()
                assert logged.call_count == 2
        except Exception:
            raise
        finally:
            pass

    def test_every_part_is_counted(self, tmp_path: Path) -> None:
        """Block or device, filters, waiting sound and output device; nothing while stopped."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            engine = stack.m_engine
            master = engine.m_get_output_bus().m_get_master()
            microphone = stack.m_factory.m_last_stream
            assert microphone is not None
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            assert self.c_Total(stack) == pytest.approx(BLOCK_MS + FILTERS_MS + fill_ms, abs=0.2)

            microphone.m_latency_ms = 25.0
            assert self.c_Total(stack) == pytest.approx(25.0 + FILTERS_MS + fill_ms, abs=0.2)

            assert master.m_close()
            assert self.c_Total(stack) == pytest.approx(25.0 + FILTERS_MS, abs=0.2)

            assert engine.m_stop().m_is_ok()
            assert self.c_Total(stack) == 0.0
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_the_list_adds_up_to_the_total(self, tmp_path: Path) -> None:
        """The devices count in the first and last row; without sound the list stays, unmeasured."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.side_effect = Estimate_Filters
            reporter = VoiceDelayReporter(estimator, stack.m_engine, stack.m_telemetry)
            microphone = stack.m_factory.m_last_stream
            assert microphone is not None
            microphone.m_latency_ms = 25.0
            rows = reporter.m_get_rows().m_get_data()
            assert rows is not None
            first, middle, last = rows
            assert (first.m_waiting_ms, first.m_own_ms) == pytest.approx(
                (BLOCK_MS, 25.0 - BLOCK_MS)
            )
            assert middle.m_get_total_ms() == FILTERS_MS and last.m_waiting_ms > 0.0
            total_ms = round(sum(row.m_get_total_ms() for row in rows), 1)
            fields = reporter.m_get_state_fields().m_get_data()
            assert fields is not None and fields["voice_delay_ms"] == total_ms
            assert fields["node_delays"] == [row.m_to_dict() for row in rows]
            assert reporter.s_SumMs(rows) == total_ms

            assert stack.m_engine.m_stop().m_is_ok()
            silent = reporter.m_get_rows().m_get_data()
            assert silent and not any(row.m_is_measured for row in silent)
            assert silent[1].m_own_ms == FILTERS_MS and reporter.s_SumMs(silent) == 0.0
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_the_computing_time_counts(self, tmp_path: Path) -> None:
        """The newest packet's computing time is added in ms; without a packet it is 0."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            assert stack.m_telemetry.m_get_latest().m_is_err()
            without_packet = self.c_Total(stack)
            assert without_packet > 0.0

            packet = create_autospec(PipelineTelemetryPacket, instance=True)
            packet.m_total_dsp_us = 4000.0
            telemetry = create_autospec(ITelemetryPacketSource, instance=True)
            telemetry.m_get_latest.return_value = ServiceResult.s_Ok(packet)
            assert self.c_Total(stack, telemetry) == pytest.approx(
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
            config = AudioEngineConfig(m_input_device_index=1, m_input_sample_rate=microphone_rate)
            assert engine.m_reconfigure(config).m_is_ok()
            master = engine.m_get_output_bus().m_get_master()
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            block_ms = stack.BLOCK * 1000 / microphone_rate
            assert self.c_Total(stack) == pytest.approx(block_ms + FILTERS_MS + fill_ms, abs=0.2)
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_the_output_device_counts(self, tmp_path: Path) -> None:
        """The delay the virtual input reports is part of the total."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            master = stack.m_engine.m_get_output_bus().m_get_master()
            before = self.c_Total(stack)
            assert master.m_open(7, "Cable", stack.RATE, stack.BLOCK).m_is_ok()
            opened = stack.m_factory.m_last_output_stream
            assert opened is not None
            opened.m_latency_ms = 12.0
            fill_ms = float(master.m_get_status_dict()["fill_ms"])
            assert self.c_Total(stack) == pytest.approx(
                BLOCK_MS + FILTERS_MS + fill_ms + 12.0, abs=0.2
            )
            assert before < self.c_Total(stack)
        except Exception:
            raise
        finally:
            stack.m_close()

    def test_telemetry_warning_uses_zero_but_telemetry_error_fails(self, tmp_path: Path) -> None:
        """Missing first packet (WARNING) counts as 0 ms; telemetry read failure (ERROR) fails."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.side_effect = Estimate_Filters
            telemetry = create_autospec(ITelemetryPacketSource, instance=True)

            telemetry.m_get_latest.return_value = ServiceResult.s_Err(
                "No telemetry packet yet", code=StatusCode.NO_DATA
            )
            warning_res = VoiceDelayReporter(estimator, stack.m_engine, telemetry).m_get_rows()
            assert warning_res.m_is_ok()
            assert warning_res.m_get_data() is not None

            telemetry.m_get_latest.return_value = ServiceResult.s_Err(
                "Telemetry queue broken", code=StatusCode.ERROR
            )
            error_res = VoiceDelayReporter(estimator, stack.m_engine, telemetry).m_get_rows()
            assert error_res.m_is_err()

            telemetry.m_get_latest.return_value = ServiceResult(
                success=True, code=StatusCode.OK, message="", data=None
            )
            none_payload_res = VoiceDelayReporter(
                estimator, stack.m_engine, telemetry
            ).m_get_rows()
            assert none_payload_res.m_is_err()
        except Exception:
            raise
        finally:
            stack.m_close()

    @pytest.mark.parametrize("bad_value", [float("inf"), float("-inf"), float("nan"), -1.0])
    def test_non_finite_or_negative_delay_terms_fail(
        self, tmp_path: Path, bad_value: float
    ) -> None:
        """Non-finite or negative delay terms fail rather than emitting NaN or Infinity."""
        stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
        try:
            estimator = create_autospec(NodeDelayEstimator, instance=True)
            estimator.m_estimate.side_effect = partial(Estimate_Filters, own_ms=bad_value)
            bad_estimator_res = VoiceDelayReporter(
                estimator, stack.m_engine, stack.m_telemetry
            ).m_get_rows()
            assert bad_estimator_res.m_is_err()

            estimator.m_estimate.side_effect = Estimate_Filters
            packet = create_autospec(PipelineTelemetryPacket, instance=True)
            packet.m_total_dsp_us = bad_value
            telemetry = create_autospec(ITelemetryPacketSource, instance=True)
            telemetry.m_get_latest.return_value = ServiceResult.s_Ok(packet)
            bad_compute_res = VoiceDelayReporter(
                estimator, stack.m_engine, telemetry
            ).m_get_rows()
            assert bad_compute_res.m_is_err()

            microphone = stack.m_factory.m_last_stream
            assert microphone is not None
            microphone.m_latency_ms = bad_value
            bad_input_res = VoiceDelayReporter(
                estimator, stack.m_engine, stack.m_telemetry
            ).m_get_rows()
            assert bad_input_res.m_is_err()
        except Exception:
            raise
        finally:
            stack.m_close()
