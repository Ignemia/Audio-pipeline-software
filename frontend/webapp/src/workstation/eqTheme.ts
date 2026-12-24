// Colours and font of the equalizer plot. A canvas cannot use CSS variables, so the first four repeat
// the tokens of ws-1-shell-canvas-nodes.styl; tests/eqTheme.test.ts keeps them equal.
export const EQ_THEME = {
  textMuted: '#8a96a8', // --text-muted
  accent: '#5e72e4', // --accent
  accentLight: '#7789f2', // --accent-light
  danger: '#f5365c', // --danger
  pointLabel: '#ffffff',
  gridZero: '#263145',
  gridDb: '#181f2c',
  gridHz: '#141a27',
  removedFill: 'rgba(245, 54, 92, 0.14)',
  actualLine: 'rgba(45, 206, 137, 0.8)',
  handleLine: 'rgba(138, 150, 168, 0.6)',
  afterFill: 'rgba(56, 189, 248, 0.15)',
  afterLine: 'rgba(56, 189, 248, 0.6)',
  afterLabel: '#38bdf8',
  beforeLine: 'rgba(176, 186, 204, 0.55)',
} as const;

const PLOT_FONT = 'Cascadia Code, Consolas, monospace';
export const PLOT_SMALL_FONT = `8.5px ${PLOT_FONT}`;
export const PLOT_POINT_FONT = `bold 9.5px ${PLOT_FONT}`;
