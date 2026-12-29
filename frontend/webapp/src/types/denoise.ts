// The words of AI Denoise that the page shares with the app. They mirror the Python enums InferenceDevice,
// InferenceDeviceKey, DenoiseEngineId, DenoiseHealth, DenoiseFailPolicy and DenoiseGpuPriority;
// tests/test_config/test_denoise_gui_defaults.py compares them.

/** Kind of hardware a model runs on. */
export type DeviceKind = 'cpu' | 'directml' | 'npu' | 'apple_gpu';
/** The device the user picks for noise removal. */
export type InferenceDeviceKey = 'auto' | 'cpu' | 'gpu' | 'npu' | 'apple';
/** A noise removal model, or the app's own choice. */
export type DenoiseEngineId = 'auto' | 'inworld' | 'dpdfnet8' | 'dpdfnet2' | 'fastenhancer_s' | 'fastenhancer_m';
/** What noise removal does now. */
export type DenoiseHealth = 'not_built' | 'off' | 'warming_up' | 'running' | 'dry' | 'missing_model' | 'fault';
/** What is sent on when noise removal fails. */
export type DenoiseFailPolicy = 'dry' | 'mute';
/** Whether noise removal gets priority on the graphics card. */
export type DenoiseGpuPriority = 'auto' | 'on' | 'off';
