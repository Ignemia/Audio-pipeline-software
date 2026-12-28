"""How much later the voice arrives at the virtual input than it was spoken."""

from src.app.chain_delay_reporter import ChainDelayReporter
from src.audio import AudioEngineService, MasterOutputConstants
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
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

    def m_get_total_ms(self) -> ServiceResult[float]:
        """Return the total delay in ms, rounded to one decimal; 0.0 while no sound runs.

        The result is an error when a part cannot be read: a smaller sum would mislead.
        """
        try:
            if not self.__m_engine.m_is_running() or not self.__m_chain.m_has_complete_path():
                return ServiceResult.s_Ok(0.0)
            chain = self.__m_chain.m_get_delay_ms()
            chain_ms = chain.m_get_data()
            if not chain.m_is_ok() or chain_ms is None:
                return self.__m_fail(chain.m_get_message())
            latest = self.__m_telemetry.m_pop_latest()
            packet = latest.m_get_data()
            computing_ms = 0.0  # before the first block there is no packet
            if latest.m_is_ok() and packet is not None:
                computing_ms = packet.m_get_total_dsp_us() / self.US_PER_MS
            total_ms = self.__m_get_input_ms() + chain_ms + computing_ms + self.__m_get_output_ms()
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
        """Return what the microphone stream reports, but at least one block of audio."""
        try:
            config = self.__m_engine.m_get_config()
            block_ms = (
                config.m_get_buffer_size_samples()
                * DspConstants.MS_PER_SEC
                / config.m_get_input_sample_rate()  # the microphone's own rate
            )
            stream = self.__m_engine.m_input_stream
            return max(block_ms, stream.m_get_latency_ms() if stream is not None else 0.0)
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
            return float(sink[keys.KEY_FILL_MS]) + float(sink[keys.KEY_DEVICE_LATENCY_MS])
        except Exception as exc:
            raise RuntimeError("Output delay unavailable") from exc
        finally:
            pass
