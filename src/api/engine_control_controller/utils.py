"""Device resolution helper for EngineControlController."""

from src.api.controller_constants import ControllerConstants
from src.api.resolved_input_device import ResolvedInputDevice
from src.audio import (
    AudioDeviceDirection,
    AudioEngineConfig,
    DeviceDiscoveryService,
)
from src.common import JsonNumber
from src.config import PipelineStateStoreService, SettingsJsonKeys
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphConstants
from src.dsp_nodes.io_common import IoNodeParamKeys


def Api_Get_Present_Mic_Names(
    graph: AudioGraphService, state_store: PipelineStateStoreService | None
) -> tuple[str, ...]:
    """Return the names the present microphone has in the input node and in the settings."""
    try:
        names: list[str] = []
        in_node = graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
        if in_node is not None:
            names.append(str(in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV, "")))
        if state_store is not None:
            saved = state_store.m_get_document_snapshot().m_get_global_settings()
            names.append(saved.m_get_input_device_name())
        return tuple(names)
    except Exception as exc:
        raise RuntimeError(f"Present microphone unknown: {exc}") from exc
    finally:
        pass


def Api_Resolve_Input_Device(
    discovery: DeviceDiscoveryService,
    current_cfg: AudioEngineConfig,
    payload: dict[str, object],
    present_names: tuple[str, ...] = (),
) -> ServiceResult[ResolvedInputDevice]:
    """Return the microphone the payload asks for, else the present one; an error on a failure.

    The name decides; the index counts without a name or to tell equal names apart. A microphone
    that is not there is refused, unless it is the present one (present_names) sent again.
    """
    try:
        discovery.m_ensure_scanned()

        dev_idx = current_cfg.m_get_input_device_index()
        in_rate = current_cfg.m_get_input_sample_rate()
        std_rate = current_cfg.m_get_sample_rate() or DspBaseConstants.DEFAULT_SAMPLE_RATE
        raw_idx = JsonNumber.s_Int(payload.get(SettingsJsonKeys.INPUT_DEVICE_INDEX))
        raw_mic_name = payload.get(SettingsJsonKeys.MIC_ALIAS) or payload.get(
            SettingsJsonKeys.INPUT_DEVICE_NAME
        )

        mic_name = raw_mic_name.strip() if isinstance(raw_mic_name, str) else ""
        found = (
            discovery.m_find_device_by_index(raw_idx).m_get_data()
            if raw_idx is not None
            else None
        )
        if mic_name and (found is None or found.m_get_name().lower() != mic_name.lower()):
            # Indices move with every rescan: only the name says which microphone was picked.
            found = discovery.m_find_device_by_name(
                mic_name, AudioDeviceDirection.INPUT
            ).m_get_data()

        if found is not None:
            return ServiceResult.s_Ok(
                ResolvedInputDevice(
                    m_device_index=found.m_get_index(),
                    m_sample_rate=found.m_pick_rate(std_rate) or in_rate,
                    m_name=found.m_get_name(),
                    m_host_api=found.m_get_host_api().value,
                    m_recommended_buffer=found.m_get_recommended_buffer_size(std_rate),
                )
            )
        is_kept = (
            mic_name.lower() in {name.strip().lower() for name in present_names}
            if mic_name
            else raw_idx in (None, dev_idx)
        )
        if not is_kept:
            return ServiceResult.s_Err(
                ControllerConstants.MSG_MIC_NOT_FOUND.format(mic=mic_name or raw_idx),
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(ResolvedInputDevice(dev_idx, in_rate, mic_name or None))
    except Exception as exc:
        return ServiceResult.s_Err(f"Input device lookup failed: {exc}")
    finally:
        pass
