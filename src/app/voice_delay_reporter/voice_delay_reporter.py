"""How much later the voice arrives at the virtual input than it was spoken."""

import math

from src.app.chain_delay_reporter import ChainDelayReporter
from src.audio import AudioEngineService, MasterOutputConstants
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspConstants
from src.visualizer import ITelemetryPacketSource


class VoiceDelayReporter:
    """Adds up microphone buffer, filters, computing time and output buffer."""

    US_PER_MS: float = 1000.0

    def __init__(
        self,
        chain: ChainDelayReporter,
        engine: AudioEngineService,
        telemetry: ITelemetryPacketSource,
    ) -> None:
        """chain knows how long the filters hold the voice back."""
        try:
            self.__m_chain: ChainDelayReporter = chain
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

    def m_get_total_ms(self) -> ServiceResult[float]:
        """Return the total delay in ms, rounded to one decimal; 0.0 while no sound runs.

        The result is an error when a part cannot be read: a smaller sum would mislead.
        """
        try:
            if not self.__m_engine.m_is_running():
                self.__m_has_failed = False
                return ServiceResult.s_Ok(0.0)
            chain = self.__m_chain.m_get_delay_ms()
            if not chain.m_is_ok():
                return self.__m_fail(chain.m_get_message())
            chain_ms = chain.m_get_data()
            if chain_ms is None:
                self.__m_has_failed = False
                return ServiceResult.s_Ok(0.0)
            latest = self.__m_telemetry.m_pop_latest()
            if latest.m_get_code() == StatusCode.WARNING:
                computing_ms = 0.0  # before the first block there is no packet
            elif not latest.m_is_ok():
                return self.__m_fail(latest.m_get_message())
            else:
                packet = latest.m_get_data()
                if packet is None:
                    return self.__m_fail("Telemetry packet missing")
                computing_ms = packet.m_get_total_dsp_us() / self.US_PER_MS
            input_ms = self.__m_get_input_ms()
            output_ms = self.__m_get_output_ms()
            parts = (
                ("input", input_ms),
                ("filter", chain_ms),
                ("computing", computing_ms),
                ("output", output_ms),
            )
            for label, delay_ms in parts:
                if not VoiceDelayReporter.c_IsValidMs(delay_ms):
                    return self.__m_fail(f"Invalid {label} delay: {delay_ms}")
            total_ms = input_ms + chain_ms + computing_ms + output_ms
            if not VoiceDelayReporter.c_IsValidMs(total_ms):
                return self.__m_fail(f"Invalid total delay: {total_ms}")
            self.__m_has_failed = False
            return ServiceResult.s_Ok(round(total_ms, 1))
        except Exception as exc:
            return self.__m_fail(str(exc))
        finally:
            pass

    def __m_fail(self, reason: str) -> ServiceResult[float]:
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

    def __m_get_input_ms(self) -> float:
        """Return what the microphone stream reports, but at least one block of audio.

        Sub-millisecond StreamingResampler FIR group delay (~0.2-0.5 ms on sample-rate
        mismatch) is intentionally omitted.
        """
        try:
            config = self.__m_engine.m_get_config()
            block_ms = (
                config.m_get_buffer_size_samples()
                * DspConstants.MS_PER_SEC
                / config.m_get_input_sample_rate()  # the microphone's own rate
            )
            stream = self.__m_engine.m_input_stream
            stream_ms = stream.m_get_latency_ms() if stream is not None else 0.0
            if not VoiceDelayReporter.c_IsValidMs(block_ms):
                raise ValueError(f"Invalid block delay: {block_ms}")
            if not VoiceDelayReporter.c_IsValidMs(stream_ms):
                raise ValueError(f"Invalid microphone stream delay: {stream_ms}")
            return max(block_ms, stream_ms)
        except Exception as exc:
            raise RuntimeError("Microphone delay unavailable") from exc
        finally:
            pass

    def __m_get_output_ms(self) -> float:
        """Return the waiting sound and the device's own delay; 0.0 without a virtual input."""
        try:
            keys = MasterOutputConstants
            sink = self.__m_engine.m_output_bus.m_get_master().m_get_status_dict()
            if sink.get(keys.KEY_STATE) != keys.STATE_STREAMING:
                return 0.0
            fill_ms = float(sink[keys.KEY_FILL_MS])
            device_ms = float(sink[keys.KEY_DEVICE_LATENCY_MS])
            if not VoiceDelayReporter.c_IsValidMs(fill_ms) or not VoiceDelayReporter.c_IsValidMs(
                device_ms
            ):
                raise ValueError(f"Invalid output delay: fill={fill_ms}, device={device_ms}")
            return fill_ms + device_ms
        except Exception as exc:
            raise RuntimeError("Output delay unavailable") from exc
        finally:
            pass
