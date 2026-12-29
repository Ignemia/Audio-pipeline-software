"""Device lookup, counters of the engine and request values for EngineControlController."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.api.present_microphone import PresentMicrophone
from src.api.resolved_input_device import ResolvedInputDevice
from src.audio import (
    AudioDeviceDirection,
    AudioEngineConfig,
    AudioEngineConstants,
    DeviceDiscoveryService,
)
from src.common import JsonNumber
from src.config import ISettingsReader, SettingsJsonKeys, SettingsSchemaConstants
from src.diagnostics import IEngineStatusView
from src.dsp_core import DspBaseConstants, NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import GraphConstants, INodeGraphView
from src.dsp_nodes.io_common import IoNodeParamKeys


def Api_Describe_Dsp_Errors(engine: IEngineStatusView) -> dict[str, object]:
    """Return how many DSP errors there were and the newest one."""
    try:
        return {
            ApiResponseKeys.COUNT: engine.m_get_dsp_error_count(),
            ApiResponseKeys.LAST_ERROR: engine.m_get_last_dsp_error(),
        }
    except Exception as exc:
        raise RuntimeError(f"DSP errors could not be read: {exc}") from exc
    finally:
        pass


def Api_Count_Microphone_Losses(engine: IEngineStatusView) -> int | None:
    """Return how often sound was lost between the microphone and the filters.

    Windows loses it before the app gets it, or the filters are too slow to take it from the input
    ring. None when the counters cannot be read.
    """
    try:
        metrics = engine.m_get_ring_metrics()
        return sum(
            metrics[name].m_get_overrun_count()
            for name in (AudioEngineConstants.KEY_MICROPHONE, AudioEngineConstants.KEY_INPUT_RING)
        )
    except Exception:
        return None
    finally:
        pass


def Api_Get_Present_Mic(
    graph: INodeGraphView, state_store: ISettingsReader | None
) -> PresentMicrophone:
    """Return the names and the sound system the input node and the settings hold."""
    try:
        names: list[str] = []
        host_api = ""
        in_node = graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
        if in_node is not None:
            names.append(str(in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV, "")))
        if state_store is not None:
            saved = state_store.m_get_document_snapshot().m_get_global_settings()
            names.append(saved.m_get_input_device_name())
            host_api = saved.m_get_input_device_host_api()
        return PresentMicrophone(tuple(names), host_api)
    except Exception as exc:
        raise RuntimeError(f"Present microphone unknown: {exc}") from exc
    finally:
        pass


def Api_Resolve_Input_Device(
    discovery: DeviceDiscoveryService,
    current_cfg: AudioEngineConfig,
    payload: dict[str, object],
    present: PresentMicrophone = PresentMicrophone(),  # noqa: B008 - it cannot change
) -> ServiceResult[ResolvedInputDevice]:
    """Return the microphone the payload asks for, else the present one; an error on a failure.

    The name decides; the index counts without a name or to tell equal names apart. A microphone
    that is not there is refused, unless it is the present one sent again. Where a microphone is
    listed once per sound system, the saved system goes first.
    """
    try:
        discovery.m_ensure_scanned()

        dev_idx = current_cfg.m_input_device_index
        in_rate = current_cfg.m_input_sample_rate
        std_rate = current_cfg.m_sample_rate or DspBaseConstants.DEFAULT_SAMPLE_RATE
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
        if not is_kept:
            return ServiceResult.s_Err(
                ControllerConstants.MSG_MIC_NOT_FOUND.format(mic=mic_name or raw_idx),
                code=StatusCode.NOT_FOUND,
            )
        return ServiceResult.s_Ok(ResolvedInputDevice(dev_idx, in_rate, mic_name or None))
    except Exception as exc:
        return ServiceResult.s_Err(f"Input device lookup failed: {exc}")
    finally:
        pass


def Api_Parse_App_Mode(payload: dict[str, object]) -> ServiceResult[NodeConfigMode | None]:
    """Return the sent app mode, None when none was sent."""
    try:
        if SettingsJsonKeys.APP_MODE not in payload:
            return ServiceResult.s_Ok(None)
        mode = NodeConfigMode.s_TryFromStr(payload[SettingsJsonKeys.APP_MODE])
        if mode is None:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(mode)
    except Exception:
        raise
    finally:
        pass
