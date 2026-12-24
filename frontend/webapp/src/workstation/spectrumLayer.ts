// Live spectrum behind the equalizer curve (M-15): the curve's frequency axis and dB per pixel.
import type { NodeBaseState } from '../types/pipeline.ts';
import { PLOT_SPAN_DB, xOfHz } from './eqView.ts';
import type { SpectrumFrame } from './spectrumStream.ts';

export const SPECTRUM_TOP_DB = -8; // top edge of the plot, dBFS
export const SPECTRUM_BOTTOM_DB = SPECTRUM_TOP_DB - PLOT_SPAN_DB; // bottom edge: the scale of the curve
export const SPECTRUM_SILENCE_DB = -90; // quieter than this, nothing is left of a fading picture

const AFTER_FILL = 'rgba(56, 189, 248, 0.15)';
const AFTER_LINE = 'rgba(56, 189, 248, 0.6)';
const BEFORE_LINE = 'rgba(176, 186, 204, 0.55)';
const AFTER_LABEL = '#38bdf8';
const BEFORE_LABEL = '#8a96a8';
const LABEL_FONT = '8.5px Cascadia Code, Consolas, monospace';
const LABEL_Y = 9;
const LABEL_RIGHT = 6;
const LABEL_GAP = 8;

export interface SpectrumSeries {
  side: 'after' | 'before';
  levels: number[];
}

export interface PlotPoint { x: number; y: number }

/** Height of a level on the spectrum's scale; levels outside it are cut here, only for drawing. */
export function spectrumY(db: number, height: number): number {
  const shown = Math.max(SPECTRUM_BOTTOM_DB, Math.min(SPECTRUM_TOP_DB, db));
  return ((SPECTRUM_TOP_DB - shown) / PLOT_SPAN_DB) * height;
}

export function spectrumPoints(freqs: number[], levels: number[], width: number, height: number): PlotPoint[] {
  return freqs.map((hz, i) => ({ x: xOfHz(hz, width), y: spectrumY(levels[i], height) }));
}

/** The output gain contained in the level after the equalizer; a bypassed one adds none. */
export function outputGainInSpectrum(state: NodeBaseState): number {
  return state.bypassed ? 0 : Number(state.outGain) || 0;
}

/**
 * What to draw, lowest first: the level after the equalizer and, with View A/B, the level before it.
 * The output gain is taken off the level after, so it lies below "before" exactly where the curve cuts.
 */
export function seriesToDraw(frame: SpectrumFrame | null, viewAb: boolean, outGainDb = 0): SpectrumSeries[] {
  if (!frame) return [];
  const series: SpectrumSeries[] = [{ side: 'after', levels: frame.after.map((db) => db - outGainDb) }];
  if (viewAb) series.push({ side: 'before', levels: frame.before });
  return series.filter((one) => one.levels.some((db) => db > SPECTRUM_BOTTOM_DB));
}

function trace(ctx: CanvasRenderingContext2D, points: PlotPoint[]): void {
  points.forEach((point, i) => {
    if (i === 0) ctx.moveTo(point.x, point.y);
    else ctx.lineTo(point.x, point.y);
  });
}

function fillUnder(ctx: CanvasRenderingContext2D, points: PlotPoint[], height: number): void {
  ctx.fillStyle = AFTER_FILL;
  ctx.beginPath();
  trace(ctx, points);
  ctx.lineTo(points[points.length - 1].x, height);
  ctx.lineTo(points[0].x, height);
  ctx.closePath();
  ctx.fill();
}

// Top right corner: the grid's labels are on the left edge and along the bottom.
function drawNames(ctx: CanvasRenderingContext2D, width: number): void {
  ctx.font = LABEL_FONT;
  ctx.textAlign = 'right';
  ctx.fillStyle = AFTER_LABEL;
  ctx.fillText('after', width - LABEL_RIGHT, LABEL_Y);
  ctx.fillStyle = BEFORE_LABEL;
  ctx.fillText('before', width - LABEL_RIGHT - ctx.measureText('after').width - LABEL_GAP, LABEL_Y);
  ctx.textAlign = 'left';
}

export function drawSpectrum(
  ctx: CanvasRenderingContext2D, frame: SpectrumFrame | null, viewAb: boolean, width: number, height: number,
  outGainDb = 0
): void {
  const series = seriesToDraw(frame, viewAb, outGainDb);
  if (!frame || series.length === 0) return;
  ctx.lineWidth = 1;
  ctx.lineJoin = 'round';
  for (const { side, levels } of series) {
    const points = spectrumPoints(frame.freqs, levels, width, height);
    if (side === 'after') fillUnder(ctx, points, height);
    ctx.strokeStyle = side === 'after' ? AFTER_LINE : BEFORE_LINE;
    ctx.beginPath();
    trace(ctx, points);
    ctx.stroke();
  }
  if (viewAb) drawNames(ctx, width);
}

/** Redraw the layer canvas at the screen's pixel density; its size is set only when it changed. */
export function paintSpectrumLayer(
  canvas: HTMLCanvasElement | null, frame: SpectrumFrame | null, viewAb: boolean, pixelRatio: number,
  outGainDb = 0
): boolean {
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !ctx || !canvas.clientWidth || !canvas.clientHeight) return false;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const deviceWidth = Math.round(width * pixelRatio);
  const deviceHeight = Math.round(height * pixelRatio);
  if (canvas.width !== deviceWidth) canvas.width = deviceWidth;
  if (canvas.height !== deviceHeight) canvas.height = deviceHeight;
  ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  ctx.clearRect(0, 0, width, height);
  drawSpectrum(ctx, frame, viewAb, width, height, outGainDb);
  return true;
}
