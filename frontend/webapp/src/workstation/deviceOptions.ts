// The entries of the device lists.
import { NO_ANSWER_TEXT } from '../constants/toastConstants.ts';

/** What an entry stands for: a device name, or a choice that holds one. */
export type DeviceValue = string | { device: string };

/** One entry of a device list. */
export interface DeviceOption<V extends DeviceValue = string> {
  value: V;
  label: string;
}

/** How the last read of a list went; null before the first one, 'unreadable' when the app answers but cannot read the devices. */
export type ReadOutcome = boolean | null | 'unreadable';

export const UNREADABLE_TEXT = 'The sound devices could not be read';

/** Why a list is empty although nothing is known to be missing; empty once the list was read. */
export function unreadText(read: ReadOutcome): string {
  if (read === null) return 'Looking for devices…';
  if (read === 'unreadable') return UNREADABLE_TEXT;
  return read ? '' : NO_ANSWER_TEXT;
}

/** What stands behind a saved device that is not listed: only a list that was read shows that it is missing. */
export function unlistedReason(read: ReadOutcome): string {
  if (read === null) return 'looking for devices…';
  if (read === 'unreadable') return 'could not be checked';
  return read ? 'not connected' : 'the app does not answer';
}

/** The device name a value stands for; empty for the default device or none. */
function deviceName(value: DeviceValue): string {
  return typeof value === 'string' ? value : value.device;
}

/**
 * The list with the saved device added at its end when it is not listed, so the field can show it.
 * `title` names a device that is saved by an id nobody can read.
 */
export function withSavedDevice<V extends DeviceValue>(
  options: DeviceOption<V>[], saved: V, why = 'not connected', title = deviceName(saved),
): DeviceOption<V>[] {
  const name = deviceName(saved);
  if (!name || options.some((option) => deviceName(option.value) === name)) return options;
  return [...options, { value: saved, label: `${title} (${why})` }];
}
