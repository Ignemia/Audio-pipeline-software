/** The words of the list for the browser's own output, used wherever a message names it. */
export const SYSTEM_SPEAKERS_TEXT = 'the speakers Windows is using';

/** What the Monitor button stands for. */
export type MonitorButtonState = 'off' | 'on' | 'server' | 'waiting';

/** How each state looks. Off and plain on need no words: the fill of the button says it. */
export const MONITOR_BUTTON_LOOKS: Record<MonitorButtonState, { cls: string; label: string; hasLabel: boolean }> = {
  off: { cls: '', label: 'OFF', hasLabel: false },
  on: { cls: 'is-active', label: 'ON', hasLabel: false },
  server: { cls: 'is-active', label: 'ON (APP)', hasLabel: true },
  waiting: { cls: 'is-muted-note', label: 'CLICK TO LISTEN', hasLabel: true },
};
