"""Device resolution helper for EngineControlController."""

from src.api.resolved_input_device import ResolvedInputDevice
from src.audio import (
    AudioDeviceDirection,
    AudioEngineConfig,
    DeviceDiscoveryService,
)
from src.common import JsonNumber
from src.config import SettingsJsonKeys
from src.dsp_core import DspBaseConstants, ServiceResult


def Api_Resolve_Input_Device(
    discovery: DeviceDiscoveryService,
    current_cfg: AudioEngineConfig,
    payload: dict[str, object],
) -> ServiceResult[ResolvedInputDevice]:
    """Return the microphone the payload asks for, else the present one; an error on a failure.

    The name decides; the index counts without a name or to tell equal names apart.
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
        if not mic_name and raw_idx is not None:
            dev_idx = raw_idx
        return ServiceResult.s_Ok(ResolvedInputDevice(dev_idx, in_rate, mic_name or None))
    except Exception as exc:
        return ServiceResult.s_Err(f"Input device lookup failed: {exc}")
    finally:
        pass
