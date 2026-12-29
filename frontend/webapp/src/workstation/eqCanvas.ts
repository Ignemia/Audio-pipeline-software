// Equalizer plot: grid, removed regions, the two backend lines, points and tangent handles.
import { EQ_MAX_DB, EQ_MAX_HZ, EQ_MIN_HZ } from '../constants/eqLimits';
import { scaleCanvas } from './canvasScale';
import { gainTag } from './eqGeometry';
import { formatHz } from './eqMath';
import { EQ_THEME, PLOT_POINT_FONT, PLOT_SMALL_FONT, PLOT_SMALL_TEXT_PX } from '../constants/eqTheme';
import { dbToY, gainLabelY, handleEnd, slopeAt, xOfHz, type EqResponse } from './eqView';
import { signedText } from './minusSign';

/** Place of one band on the plot. */
export interface EqPoint { x: number; y: number; index: number }
/** Place of a slope handle beside its band. */
export interface EqHandle extends EqPoint { side: number }
/** What the equalizer plot is drawn from. */
export interface EqDrawInput {
  gains: number[];
  frequencies: number[];
  slopes: number[];
  slopeManual: number[];
  response: EqResponse | null;
  showHandles: boolean;
  hovered: number;
  dragged: number;
}
/** Where the points and handles were drawn, for dragging them. */
export interface EqDrawResult { points: EqPoint[]; handles: EqHandle[] }

const GRID_STEP_DB = 6;
const GRID_DB = Array.from({ length: (2 * EQ_MAX_DB) / GRID_STEP_DB + 1 }, (_, i) => i * GRID_STEP_DB - EQ_MAX_DB);
const GRID_HZ = [50, 100, 200, 500, 1000, 2000, 5000, 10000];
const LINE_FLOOR_DB = -30; // below the plot: a removed range must not draw the line endlessly far down

/** One straight line in the current colour. */
function line(ctx: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number): void {
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.stroke();
}

/** Clears the plot and draws the gain and frequency lines with their labels. */
function drawGrid(ctx: CanvasRenderingContext2D, width: number, height: number): void {
  ctx.clearRect(0, 0, width, height); // the box has the background colour, and the spectrum lies behind
  ctx.lineWidth = 1;
  ctx.font = PLOT_SMALL_FONT;
  for (const db of GRID_DB) {
    ctx.strokeStyle = db === 0 ? EQ_THEME.gridZero : EQ_THEME.gridDb;
    line(ctx, 0, dbToY(db, height), width, dbToY(db, height));
    ctx.fillStyle = EQ_THEME.textMuted;
    ctx.fillText(`${signedText(db, 0)}dB`, 4, gainLabelY(db, height, PLOT_SMALL_TEXT_PX));
  }
  ctx.strokeStyle = EQ_THEME.gridHz;
  for (const hz of GRID_HZ) {
    line(ctx, xOfHz(hz, width), 0, xOfHz(hz, width), height);
    ctx.fillStyle = EQ_THEME.textMuted;
    ctx.fillText(formatHz(hz), xOfHz(hz, width) + 3, height - 4);
  }
}

/** Shades every range the equalizer removes, up to the plot's edge at its ends. */
function drawRemoved(ctx: CanvasRenderingContext2D, response: EqResponse, width: number, height: number): void {
  ctx.fillStyle = EQ_THEME.removedFill;
  for (const range of response.removed) {
    const low = range.lowHz <= EQ_MIN_HZ ? 0 : xOfHz(range.lowHz, width);
    const high = range.highHz >= EQ_MAX_HZ ? width : xOfHz(range.highHz, width);
    ctx.fillRect(low, 0, high - low, height);
  }
}

/** One of the two backend lines. */
function drawResponseLine(
  ctx: CanvasRenderingContext2D, freqs: number[], values: number[], width: number, height: number, color: string, thickness: number
): void {
  ctx.strokeStyle = color;
  ctx.lineWidth = thickness;
  ctx.lineJoin = 'round';
  ctx.beginPath();
  freqs.forEach((hz, i) => {
    const x = xOfHz(hz, width);
    const y = dbToY(Math.max(LINE_FLOOR_DB, values[i]), height);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
}

/** A filled circle: a point or a handle end. */
function drawDot(ctx: CanvasRenderingContext2D, x: number, y: number, fill: string, radius: number): void {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
}

/** Both tangent handles of a point; gives back where their ends are, for grabbing. */
function drawHandles(ctx: CanvasRenderingContext2D, input: EqDrawInput, i: number, point: EqPoint, width: number, height: number): EqHandle[] {
  const hz = input.frequencies[i];
  const slope = input.slopeManual[i] ? input.slopes[i] : slopeAt(input.response, hz);
  return [-1, 1].map((side) => {
    const end = handleEnd(input.frequencies, i, input.gains[i], slope, side, height);
    const x = xOfHz(end.hz, width);
    const y = dbToY(end.db, height);
    ctx.strokeStyle = EQ_THEME.handleLine;
    ctx.lineWidth = 1.2;
    line(ctx, point.x, point.y, x, y);
    drawDot(ctx, x, y, EQ_THEME.textMuted, 3);
    return { x, y, index: i, side };
  });
}

/** A short text above the point, or below it at the top edge, kept inside the plot. */
function drawLabel(ctx: CanvasRenderingContext2D, point: EqPoint, text: string, width: number): void {
  ctx.font = PLOT_POINT_FONT;
  const textWidth = ctx.measureText(text).width;
  const x = Math.max(4, Math.min(width - textWidth - 4, point.x - textWidth / 2));
  ctx.fillStyle = EQ_THEME.pointLabel;
  ctx.fillText(text, x, point.y < 24 ? point.y + 20 : point.y - 12);
}

/** Draws the whole plot and gives back where its points and handles are; null without a canvas. */
export function drawEqCanvas(canvas: HTMLCanvasElement | null, input: EqDrawInput): EqDrawResult | null {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return null;
  const width = parent.clientWidth;
  const height = parent.clientHeight;
  if (width <= 0 || height <= 0) return null;
  scaleCanvas(canvas, ctx, width, height);
  drawGrid(ctx, width, height);
  if (input.response) {
    drawRemoved(ctx, input.response, width, height);
    drawResponseLine(ctx, input.response.freqs, input.response.actual, width, height, EQ_THEME.actualLine, 1);
    drawResponseLine(ctx, input.response.freqs, input.response.target, width, height, EQ_THEME.accent, 2.5);
  }
  const points = input.frequencies.map((hz, i) => ({ x: xOfHz(hz, width), y: dbToY(input.gains[i] ?? 0, height), index: i }));
  const handles = input.showHandles ? points.flatMap((point, i) => drawHandles(ctx, input, i, point, width, height)) : [];
  points.forEach((point, i) => {
    const tag = gainTag(input.gains, i);
    const active = input.hovered === i || input.dragged === i;
    drawDot(ctx, point.x, point.y, tag ? EQ_THEME.danger : EQ_THEME.accentLight, active ? 6 : 4);
    if (tag) drawLabel(ctx, point, tag, width);
    if (input.dragged === i) {
      drawLabel(ctx, { ...point, y: point.y - 11 }, `${formatHz(input.frequencies[i])}  |  ${(input.gains[i] ?? 0).toFixed(1)} dB`, width);
    }
  });
  return { points, handles };
}
