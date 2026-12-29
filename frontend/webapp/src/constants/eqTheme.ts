// The canvas theme: colours and font of the equalizer, high-pass and Compare plots. A canvas cannot use
// CSS variables, so these repeat the tokens of tokens.styl; tests/eqTheme.test.ts keeps them equal.
export const EQ_THEME = {
  textMuted: '#b7b2cc', // --text-secondary
  accent: '#c3b8ff', // --accent
  accentLight: '#d5ceff', // --accent-light
  danger: '#ffadb8', // --status-danger
  pointLabel: '#f7f5ff',
  gridZero: '#55516f',
  gridDb: '#2b293c',
  gridHz: '#252334',
  removedFill: 'rgba(255, 173, 184, 0.14)',
  actualLine: 'rgba(180, 231, 198, 0.8)',
  handleLine: 'rgba(183, 178, 204, 0.6)',
  afterFill: 'rgba(179, 221, 247, 0.15)',
  afterLine: 'rgba(179, 221, 247, 0.6)',
  afterLabel: '#b3ddf7',
  beforeLine: 'rgba(170, 165, 194, 0.55)',
} as const;

export const HPF_THEME = {
  background: '#181623', // --bg-inset
  curve: '#b4e7c6', // --status-success
  cutoffLine: 'rgba(180, 231, 198, 0.4)', // --status-success
} as const;

export const WAVE_THEME = {
  trackA: '#b3ddf7', // --accent-sky
  trackB: '#b4e7c6', // --status-success
  grid: '#3a374e', // --border-default
  playhead: '#c3b8ff', // --accent
} as const;

const PLOT_FONT = '"Roboto Mono", ui-monospace, monospace';
export const PLOT_SMALL_TEXT_PX = 8.5;
export const PLOT_SMALL_FONT = `${PLOT_SMALL_TEXT_PX}px ${PLOT_FONT}`;
export const PLOT_POINT_FONT = `bold 9.5px ${PLOT_FONT}`;
