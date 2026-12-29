// The values on the Settings page before OK, and what survives looking at another view.
import type { OverarchingPresetId } from '../constants/overarchingPresets.ts';
import type { MonitorChoice } from '../types/outputRouting.ts';
import type { ConfigMode } from '../types/pipeline.ts';

/** The values of the Settings page before OK. */
export interface SettingsDraft {
  mode: ConfigMode;
  overarching: OverarchingPresetId;
  presetChanged: boolean;
  mic: string;
  micSystem: string;
  monitorChoice: MonitorChoice;
  buffer: string;
  bufferAutoMatched: boolean;
  bufferAutoNote: string;
  /** The game warning tick as the user set it; null while it was not touched. */
  gameWarning: boolean | null;
}

/** Fields the user edits one by one. The preset and the buffer have parts that belong together. */
const SINGLE_FIELDS = ['mode', 'monitorChoice', 'gameWarning'] as const;

/**
 * The draft for coming back to the page: what the user changed stays, everything else is read again.
 * `base` holds the values the page was last filled with.
 */
export function keepEdits(edited: SettingsDraft, base: SettingsDraft, fresh: SettingsDraft): SettingsDraft {
  const merged: SettingsDraft = { ...fresh };
  for (const field of SINGLE_FIELDS) {
    // Compared by content: the monitor choice is an object.
    if (JSON.stringify(edited[field]) !== JSON.stringify(base[field])) Object.assign(merged, { [field]: edited[field] });
  }
  // The name and the sound system name one microphone together.
  if (edited.mic !== base.mic || edited.micSystem !== base.micSystem) Object.assign(merged, { mic: edited.mic, micSystem: edited.micSystem });
  if (edited.presetChanged) Object.assign(merged, { overarching: edited.overarching, presetChanged: true });
  // A buffer matched to a chosen microphone is part of that choice, even when the number is the old one.
  if (edited.buffer !== base.buffer || edited.bufferAutoMatched) {
    const { buffer, bufferAutoMatched, bufferAutoNote } = edited;
    Object.assign(merged, { buffer, bufferAutoMatched, bufferAutoNote });
  }
  return merged;
}

/** The tick to show: the user's own, else what the server has now (the hotkey can change it). */
export function shownGameWarning(edit: boolean | null, live: boolean): boolean {
  return edit ?? live;
}

/** A tick put back to the server's value is no change. */
export function gameWarningEdit(ticked: boolean, live: boolean): boolean | null {
  return ticked === live ? null : ticked;
}
