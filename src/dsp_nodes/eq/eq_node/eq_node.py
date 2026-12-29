"""Visual equalizer node."""

import threading

import numpy as np

from src.dsp_core import (
    AudioNode,
    AudioNodeConstants,
    DspBaseConstants,
    DspLog,
    IAsyncWorkerNode,
    IDeferrableDesignNode,
    ILinkedParameterNode,
    IResponseCurveNode,
    NodeIds,
    NodeImplementationStatus,
    ResponseCurve,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import FaultCoverCrossfader, SampleSanitizer, ScratchBuffer
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_filter_bank import EqFilterBank
from src.dsp_nodes.eq.eq_node.enums import EqRequestOutcome
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_parameter_config import EqParameterConfig
from src.dsp_nodes.eq.eq_parameter_rules import EqParameterRules
from src.dsp_nodes.eq.eq_response_reporter import EqResponseReporter
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqNode(
    AudioNode, IAsyncWorkerNode, IResponseCurveNode, ILinkedParameterNode, IDeferrableDesignNode
):
    """Orchestrates parameters, design and filtering; DSP lives in src/dsp_math."""

    def __init__(
        self,
        node_id: str = NodeIds.EQ,
        name: str = EqConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        followed_slot: EqDesignSlot | None = None,
    ) -> None:
        """Build the flat node and its first design; with followed_slot, read designs from there."""
        try:
            self.__m_config: EqParameterConfig = EqParameterConfig()
            self.__m_slot: EqDesignSlot = followed_slot or EqDesignSlot()
            self.__m_worker: EqDesignWorker = EqDesignWorker(self.__m_slot)
            self.__m_reporter: EqResponseReporter = EqResponseReporter()
            self.__m_bank: EqFilterBank = EqFilterBank(sample_rate)
            self.__m_requested: tuple[EqSettings, int] | None = None
            self.__m_request_lock: threading.Lock = threading.Lock()
            self.__m_follower: bool = followed_slot is not None
            self.__m_is_deferred: bool = False  # a load is running: design only at its end
            self.__m_in_buf: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
            self.__m_out_buf: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            if not self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate)):
                raise RuntimeError(AudioNodeConstants.MSG_BYPASS_REFUSED)
            self.m_parameters.update(self.__m_config.m_snapshot_params())
            self.__m_request_design()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EqNode: {exc}") from exc
        finally:
            pass

    def __m_request_design(self) -> EqRequestOutcome:
        """Have the current settings designed if they are new or their design failed."""
        try:
            if self.__m_follower:
                return EqRequestOutcome.FOLLOWS_ANOTHER
            with self.__m_request_lock:
                if not self.__m_config.m_check_consistency({}).m_is_ok():
                    return EqRequestOutcome.LISTS_DISAGREE
                request = (self.__m_config.m_get_settings(self.m_config_mode), self.m_sample_rate)
                if request == self.__m_requested and not self.__m_worker.m_has_failed(request):
                    return EqRequestOutcome.UNCHANGED
                self.__m_requested = request
                if self.__m_worker.m_submit(*request):
                    return EqRequestOutcome.SUBMITTED
                return EqRequestOutcome.FAILED
        except Exception as exc:
            raise RuntimeError(f"EQ design request failed: {exc}") from exc
        finally:
            pass

    def m_on_parameters_changed(self) -> bool:
        """A single change or the end of a batch asks for a new design."""
        try:
            if self.__m_is_deferred:
                return False
            return self.__m_request_design() == EqRequestOutcome.SUBMITTED
        except Exception as exc:
            DspLog.s_Error("EQ design failed", self.m_node_id, exc=exc)
            return False
        finally:
            pass

    def m_defer_design(self) -> bool:
        """Ask for no design until m_resume_design; the last one stays in use."""
        try:
            self.__m_is_deferred = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_resume_design(self) -> bool:
        """Design the present settings if they need it; True if that was asked for."""
        try:
            self.__m_is_deferred = False
            return self.m_on_parameters_changed()
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of one value."""
        try:
            parsed = EqParameterRules.s_Parse(param_name, value)
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Validation error: {exc}", StatusCode.INVALID_PARAMETER, False
            )
        finally:
            pass

    def m_validate_parameter_batch(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Every value, then the rules between them."""
        try:
            result = super().m_validate_parameter_batch(params)
            if result.m_is_err():
                return result
            consistent = self.__m_config.m_check_consistency(params)
            return result if consistent.m_is_ok() else consistent
        except Exception as exc:
            return ServiceResult.s_Err(f"Validation error: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and store one value; the design follows once the lists agree."""
        try:
            parsed = EqParameterRules.s_Parse(param_name, value)
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            canonical = parsed.m_get_data()
            stored = list(canonical) if isinstance(canonical, list) else canonical
            known = param_name in EqParamKeys.ALL_KEYS  # other keys are kept by the base only
            if known and not self.__m_config.m_store(param_name, canonical):
                return ServiceResult.s_Err(
                    f"Failed storing EQ parameter {param_name}", StatusCode.ERROR, False
                )
            return super().m_set_parameter(param_name, stored)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting EQ parameter: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_get_linked_parameter_keys(self) -> tuple[str, ...]:
        """Return the keys of the bands, which only fit together."""
        try:
            return EqParamKeys.BAND_KEYS
        except Exception:
            return ()
        finally:
            pass

    def m_get_response_curve(self) -> ServiceResult[ResponseCurve]:
        """Report for the current settings: of the published design when it is for them."""
        try:
            consistent = self.__m_config.m_check_consistency({})
            if consistent.m_is_err():
                return consistent.m_as_error()
            settings = self.__m_config.m_get_settings(self.m_config_mode)
            return self.__m_reporter.m_get_report(
                settings, self.m_sample_rate, self.__m_slot.m_read()
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ report failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Redesign for the new rate."""
        try:
            result = super().m_set_sample_rate(sample_rate)
            if result.m_is_ok() and not self.__m_bank.m_configure(self.m_sample_rate):
                return ServiceResult.s_Err(
                    "EQ filters refused the sample rate", StatusCode.ERROR, False
                )
            return result
        except Exception as exc:
            return ServiceResult.s_Err(f"Sample rate change failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore defaults before hydration."""
        try:
            reset = self.__m_config.m_reset_defaults()
            cleared = super().m_clear_parameters()  # asks for a design unless deferred
            self.m_parameters.update(self.__m_config.m_snapshot_params())
            return cleared and reset
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero filter state and cancel a fade."""
        try:
            base = super().m_reset()
            return self.__m_bank.m_reset() and base
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Start cold after a bypass; there is no latency to fill."""
        try:
            if not self.__m_bank.m_reset():
                raise RuntimeError("EQ filters were not reset")
            return 0
        except Exception as exc:
            raise RuntimeError(f"EqNode resume failed: {exc}") from exc
        finally:
            pass

    def m_start_async_worker(self) -> ServiceResult[bool]:
        """Start the design thread."""
        try:
            if self.__m_follower:
                return ServiceResult.s_Ok(True)
            return self.__m_worker.m_start()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Stop the design thread and design any request it had not reached.

        A thread too busy to stop in time takes this last request too, so only one designs.
        """
        try:
            if self.__m_follower:
                return ServiceResult.s_Ok(True)
            result = self.__m_worker.m_stop()
            with self.__m_request_lock:
                self.__m_requested = None
            self.__m_request_design()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_async_worker_running(self) -> bool:
        """Return True while the thread runs."""
        try:
            if self.__m_follower:
                return False
            return self.__m_worker.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """A copy with its own filter state that reads this node's designs."""
        try:
            clone = EqNode(
                node_id=self.m_node_id,
                name=self.m_name,
                sample_rate=self.m_sample_rate,
                implementation_status=self.m_implementation_status,
                followed_slot=self.__m_slot,
            )
            clone.m_sync_from(self)
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning EqNode: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Filter one block."""
        try:
            count = int(audio_buffer.shape[0])
            if count <= 0:
                return audio_buffer
            self.__m_in_buf = ScratchBuffer.s_Ensure(self.__m_in_buf, count)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, count)
            src, out = self.__m_in_buf[:count], self.__m_out_buf[:count]
            SampleSanitizer.s_SanitizeInto(audio_buffer, src)
            design = self.__m_slot.m_read()
            if design is not None and self.__m_bank.m_can_take(design):
                self.__m_bank.m_apply(design)
            self.__m_bank.m_process_into(src, out, count)
            return out
        except Exception as exc:
            raise RuntimeError(f"EqNode processing failed: {exc}") from exc
        finally:
            pass
