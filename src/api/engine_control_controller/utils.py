"""Device resolution helper for EngineControlController."""

from src.audio import (
    AudioDeviceDirection,
    AudioEngineConfig,
    BufferSizePreset,
    DeviceDiscoveryService,
)
from src.common import JsonNumber
from src.config import SettingsJsonKeys
from src.dsp_core import DspBaseConstants


def Api_Resolve_Input_Device(
    discovery: DeviceDiscoveryService,
    current_cfg: AudioEngineConfig,
    payload: dict[str, object],
) -> tuple[int | None, int, str | None, str | None, BufferSizePreset | None]:
    """Resolve input device index, sample rate, name, host API, and recommended buffer size."""
    dev_idx = current_cfg.m_get_input_device_index()
    in_rate = current_cfg.m_get_input_sample_rate()
    try:
        if not discovery.m_get_cached_devices():
            discovery.m_scan_devices(force_refresh=False)

        std_rate = current_cfg.m_get_sample_rate() or DspBaseConstants.DEFAULT_SAMPLE_RATE
        dev_name: str | None = None
        host_api: str | None = None
        recommended_buf: BufferSizePreset | None = None

        raw_idx = JsonNumber.s_Int(payload.get(SettingsJsonKeys.INPUT_DEVICE_INDEX))
        raw_mic_name = payload.get(SettingsJsonKeys.MIC_ALIAS) or payload.get(
            SettingsJsonKeys.INPUT_DEVICE_NAME
        )

        if raw_idx is not None:
            dev_idx = raw_idx
            found = discovery.m_find_device_by_index(raw_idx).m_get_data()
            if found is not None:
                dev_name = found.m_get_name()
                host_api = found.m_get_host_api().value
                recommended_buf = found.m_get_recommended_buffer_size(std_rate)
                if found.m_get_supported_rates():
                    in_rate = (
                        std_rate
                        if found.m_supports_rate(std_rate)
                        else found.m_get_supported_rates()[0]
                    )
        elif isinstance(raw_mic_name, str) and raw_mic_name.strip():
            found = discovery.m_find_device_by_name(
                raw_mic_name, AudioDeviceDirection.INPUT
            ).m_get_data()
            if found is not None:
                dev_idx = found.m_get_index()
                dev_name = found.m_get_name()
                host_api = found.m_get_host_api().value
                recommended_buf = found.m_get_recommended_buffer_size(std_rate)
                if found.m_get_supported_rates():
                    in_rate = (
                        std_rate
                        if found.m_supports_rate(std_rate)
                        else found.m_get_supported_rates()[0]
                    )
            else:
                dev_name = raw_mic_name.strip()

        return (dev_idx, in_rate, dev_name, host_api, recommended_buf)
    except Exception:
        return (dev_idx, in_rate, None, None, None)
    finally:
        pass
