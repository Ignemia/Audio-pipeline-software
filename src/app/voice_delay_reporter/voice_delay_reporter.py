"""How much later the voice arrives at the virtual input than it was spoken."""

import math

from src.api import ApiResponseKeys
from src.app.node_delay_estimate import NodeDelayEstimate
from src.app.node_delay_estimator import NodeDelayEstimator
from src.audio import AudioEngineService
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_math import DspUnitConverter
from src.visualizer import ITelemetryPacketSource


class VoiceDelayReporter:
    """Lists what delays the voice, node by node; the total is the sum of that list."""

    def __init__(
        self,
        estimator: NodeDelayEstimator,
        engine: AudioEngineService,
        telemetry: ITelemetryPacketSource,
    ) -> None:
        """estimator knows how long the filters hold the voice back."""
        try:
            self.__m_estimator: NodeDelayEstimator = estimator
            self.__m_engine: AudioEngineService = engine
            self.__m_telemetry: ITelemetryPacketSource = telemetry
            self.__m_has_failed: bool = False  # an error is logged once, not at every poll
        except Exception as exc:
            raise RuntimeError("Failed to initialize VoiceDelayReporter") from exc
        finally:
            pass

    @staticmethod
    def c_IsValidMs(value: float) -> bool:
        """Return True when value is a finite, non-negative millisecond measurement."""
        try:
            return math.isfinite(value) and value >= 0.0
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_SumMs(rows: tuple[NodeDelayEstimate, ...]) -> float:
        """Return the total delay of these rows, rounded to one decimal; 0.0 while no sound runs."""
        try:
            if not all(row.m_is_measured for row in rows):
                return 0.0
            return round(sum(row.m_get_total_ms() for row in rows), 1)
        except Exception as exc:
            raise RuntimeError("Delays could not be added up") from exc
        finally:
            pass

    def m_get_state_fields(self) -> ServiceResult[dict[str, object]]:
        """Return the total delay and its rows for GET /api/state, both from one reading.

        The result is an error when a part cannot be read: a smaller sum would mislead.
        """
        try:
            read = self.m_get_rows()
            if read.m_is_err():
                return read.m_as_error()
            rows = read.m_get_data() or ()
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.VOICE_DELAY_MS: VoiceDelayReporter.s_SumMs(rows),
                    ApiResponseKeys.NODE_DELAYS: [row.m_to_dict() for row in rows],
                }
            )
        except Exception as exc:
            return self.__m_fail(str(exc)).m_as_error()
        finally:
            pass

    def m_get_rows(self) -> ServiceResult[tuple[NodeDelayEstimate, ...]]:
        """Return the delay of every node in chain order, the devices in the first and last row.

        Empty without a complete path from the microphone to the virtual input. While no sound
        runs, the rows hold what the nodes report, without a computing time.
        """
        try:
            computing = self.__m_get_computing_ms()
            if computing.m_is_err():
                return self.__m_fail(computing.m_get_message())
            estimated = self.__m_estimator.m_estimate(computing.m_get_data())
            rows = list(estimated.m_get_data() or ())
            if estimated.m_is_err():
                return self.__m_fail(estimated.m_get_message())
            if rows:
                rows[0] = rows[0].m_add_device(*self.__m_get_input_ms())
                rows[-1] = rows[-1].m_add_device(*self.__m_get_output_ms())
            for row in rows:
                if not row.m_is_valid():
                    return self.__m_fail(f"Invalid delay: {row}")
            self.__m_has_failed = False
            return ServiceResult.s_Ok(tuple(rows))
        except Exception as exc:
            return self.__m_fail(str(exc))
        finally:
            pass

    def __m_get_computing_ms(self) -> ServiceResult[float | None]:
        """Return the computing time of the newest blocks; None while no sound runs."""
        try:
            if not self.__m_engine.m_is_running():
                return ServiceResult.s_Ok(None)
            latest = self.__m_telemetry.m_get_latest()
            if latest.m_get_code() == StatusCode.NO_DATA:
                return ServiceResult.s_Ok(0.0)  # before the first block there is no packet
            packet = latest.m_get_data()
            if latest.m_is_err() or packet is None:
                return ServiceResult.s_Err(latest.m_get_message() or "Telemetry packet missing")
            computing_ms = packet.m_total_dsp_us / TimeUnitConstants.US_PER_MS
            if not VoiceDelayReporter.c_IsValidMs(computing_ms):
                return ServiceResult.s_Err(f"Invalid computing delay: {computing_ms}")
            return ServiceResult.s_Ok(computing_ms)
        except Exception as exc:
            return ServiceResult.s_Err(f"Computing time unavailable: {exc}")
        finally:
            pass

    def __m_fail(self, reason: str) -> ServiceResult[tuple[NodeDelayEstimate, ...]]:
        """Log the first failure and return the error result."""
        try:
            message = f"Total delay unavailable: {reason}"
            if not self.__m_has_failed:
                self.__m_has_failed = True
                RuntimeLog.s_Error(message)
            return ServiceResult.s_Err(message)
        except Exception as exc:
            raise RuntimeError("Delay failure could not be reported") from exc
        finally:
            pass

    def __m_get_input_ms(self) -> tuple[float, float]:
        """Return the microphone's own delay beyond one block, and the block that is waited for.

        Sub-millisecond StreamingResampler FIR group delay (~0.2-0.5 ms on sample-rate
        mismatch) is intentionally omitted.
        """
        try:
            config = self.__m_engine.m_get_config()
            block_ms = DspUnitConverter.s_SamplesToMs(
                config.m_get_buffer_size_samples(),
                config.m_input_sample_rate,  # the microphone's own rate
            )
            stream_ms = self.__m_engine.m_get_input_latency_ms()
            if not VoiceDelayReporter.c_IsValidMs(block_ms):
                raise ValueError(f"Invalid block delay: {block_ms}")
            if not VoiceDelayReporter.c_IsValidMs(stream_ms):
                raise ValueError(f"Invalid microphone stream delay: {stream_ms}")
            return max(0.0, stream_ms - block_ms), block_ms
        except Exception as exc:
            raise RuntimeError("Microphone delay unavailable") from exc
        finally:
            pass

    def __m_get_output_ms(self) -> tuple[float, float]:
        """Return the device's own delay and the waiting sound; 0.0 without a virtual input."""
        try:
            sink = self.__m_engine.m_get_output_bus().m_get_master().m_get_status()
            output_ms = sink.m_get_delay_ms()
            if not VoiceDelayReporter.c_IsValidMs(output_ms):
                raise ValueError(
                    f"Invalid output delay: fill={sink.m_fill_ms}, "
                    f"device={sink.m_device_latency_ms}"
                )
            waiting_ms = min(output_ms, sink.m_fill_ms)  # both are 0.0 unless it is streaming
            return output_ms - waiting_ms, waiting_ms
        except Exception as exc:
            raise RuntimeError("Output delay unavailable") from exc
        finally:
            pass
