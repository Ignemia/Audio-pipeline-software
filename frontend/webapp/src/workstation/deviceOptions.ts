// The entries of the device lists.

/** What an entry stands for: a device name, or a choice that holds one. */
export type DeviceValue = string | { device: string };

/** One entry of a device list. */
export interface DeviceOption<V extends DeviceValue = string> {
  value: V;
  label: string;
}

/** The device name a value stands for; empty for the default device or none. */
function deviceName(value: DeviceValue): string {
  return typeof value === 'string' ? value : value.device;
}

/** The list with the saved device added at its end when it is not listed, so the field can show it. */
export function withSavedDevice<V extends DeviceValue>(options: DeviceOption<V>[], saved: V, why = 'not connected'): DeviceOption<V>[] {
  const name = deviceName(saved);
  if (!name || options.some((option) => deviceName(option.value) === name)) return options;
  return [...options, { value: saved, label: `${name} (${why})` }];
}
