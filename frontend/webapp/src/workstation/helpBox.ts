// The help box: one at a time, beside the button that opened it.
import type { HelpKey } from '../constants/clarifications';
import { ui } from './wsState';

/** Close the help box. */
export function closeHelp(): void {
  ui.help = null;
}

/** Open the help of a setting beside its button. */
export function showHelp(ev: MouseEvent, key: HelpKey): void {
  ev.stopPropagation();
  closeHelp();
  const target = ev.currentTarget as HTMLElement | null;
  if (!target) return;
  const { left, top, bottom } = target.getBoundingClientRect();
  ui.help = { key, anchor: { left, top, bottom } };
}
