/** Saved device name and shown text of the browser's default output. */
export const MONITOR_DEFAULT_LABEL = 'Browser Page Output (OS Default)';

/** What the Monitor button stands for. */
export type MonitorButtonState = 'off' | 'on' | 'server' | 'waiting';

/** How each state looks. Off and plain on need no words: the fill of the button says it. */
export const MONITOR_BUTTON_LOOKS: Record<MonitorButtonState, { cls: string; label: string; hasLabel: boolean }> = {
  off: { cls: '', label: 'OFF', hasLabel: false },
  on: { cls: 'is-active', label: 'ON', hasLabel: false },
  server: { cls: 'is-active', label: 'ON (SERVER)', hasLabel: true },
  waiting: { cls: 'is-muted-note', label: 'CLICK TO LISTEN', hasLabel: true },
};
