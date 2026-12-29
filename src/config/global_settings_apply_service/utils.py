"""Device lookup and engine settings for GlobalSettingsApplyService."""

from dataclasses import replace

from src.audio import AudioDeviceDirection, AudioEngineConfig, DeviceDiscoveryService
from src.config.global_update_request import GlobalUpdateRequest
from src.config.i_settings_reader import ISettingsReader
from src.config.present_microphone import PresentMicrophone
from src.config.resolved_input_device import ResolvedInputDevice
from src.config.state_store_constants import StateStoreConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph import GraphConstants, INodeGraphView
from src.dsp_nodes.io_common import IoNodeParamKeys


def Config_Get_Present_Mic(
    graph: INodeGraphView, state_store: ISettingsReader
) -> PresentMicrophone:
    """Return the names and the sound system the input node and the settings hold."""
    try:
        names: list[str] = []
        in_node = graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
        if in_node is not None:
            names.append(str(in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV, "")))
        saved = state_store.m_get_document_snapshot().m_get_global_settings()
        names.append(saved.m_get_input_device_name())
        return PresentMicrophone(tuple(names), saved.m_get_input_device_host_api())
    except Exception as exc:
        raise RuntimeError(f"Present microphone unknown: {exc}") from exc
    finally:
        pass


def Config_Resolve_Input_Device(
    discovery: DeviceDiscoveryService,
    current_cfg: AudioEngineConfig,
    request: GlobalUpdateRequest,
    present: PresentMicrophone = PresentMicrophone(),  # noqa: B008 - it cannot change
) -> ServiceResult[ResolvedInputDevice]:
    """Return the microphone the request asks for, else the present one; an error on a failure.

    The name decides; the index counts without a name or to tell equal names apart. A microphone
    that is not there is refused, unless it is the present one sent again. Where a microphone is
    listed once per sound system, the saved system goes first.
    """
    try:
        scanned = discovery.m_ensure_scanned()

        dev_idx = current_cfg.m_input_device_index
        in_rate = current_cfg.m_input_sample_rate
        std_rate = current_cfg.m_sample_rate or DspBaseConstants.DEFAULT_SAMPLE_RATE
        raw_idx = request.m_mic_index
        mic_name = request.m_mic_name
        found = (
            discovery.m_find_device_by_index(raw_idx).m_get_data()
            if raw_idx is not None
            else None
        )
        if found is not None and not found.m_is_input_capable():
            found = None  # speakers and headphones have an index of their own
        if mic_name and (found is None or found.m_name.lower() != mic_name.lower()):
            # Indices move with every rescan: only the name says which microphone was picked.
            found = discovery.m_find_device_by_name(
                mic_name, AudioDeviceDirection.INPUT, present.m_host_api
            ).m_get_data()

        if found is not None:
            return ServiceResult.s_Ok(
                ResolvedInputDevice(
                    m_device_index=found.m_index,
                    m_sample_rate=found.m_pick_rate(std_rate) or in_rate,
                    m_name=found.m_name,
                    m_host_api=found.m_host_api.value,
                    m_recommended_buffer=found.m_get_recommended_buffer_size(std_rate),
                )
            )
        is_kept = (
            mic_name.lower() in {name.strip().lower() for name in present.m_names}
            if mic_name
            else raw_idx in (None, dev_idx)
        )
        if not is_kept and scanned.m_is_err():
            return scanned.m_as_error()  # nobody knows whether it is there
        if not is_kept:
            return ServiceResult.s_Err(
                StateStoreConstants.MSG_MIC_NOT_FOUND.format(mic=mic_name or raw_idx),
                code=StatusCode.NOT_FOUND,
            )
        return ServiceResult.s_Ok(ResolvedInputDevice(dev_idx, in_rate, mic_name or None))
    except Exception as exc:
        return LoggedFailure.s_Unexpected(
            exc, RuntimeEventCategory.DEVICE, StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED
        )
    finally:
        pass


def Config_Build_Engine_Config(
    current_cfg: AudioEngineConfig, request: GlobalUpdateRequest, device: ResolvedInputDevice
) -> AudioEngineConfig:
    """Return the engine settings with the microphone and the values the request asks for.

    Another microphone brings its recommended buffer size along when the request has none.
    """
    try:
        buffer_size = request.m_buffer_size
        if buffer_size is None and device.m_device_index != current_cfg.m_input_device_index:
            buffer_size = device.m_recommended_buffer
        monitor_enabled = request.m_monitor_enabled
        return replace(
            current_cfg,
            m_input_device_index=device.m_device_index,
            m_input_sample_rate=device.m_sample_rate,
            m_buffer_size=buffer_size or current_cfg.m_buffer_size,
            m_monitor_enabled=(
                current_cfg.m_monitor_enabled if monitor_enabled is None else monitor_enabled
            ),
        )
    except Exception as exc:
        raise RuntimeError(f"New engine settings unknown: {exc}") from exc
    finally:
        pass
