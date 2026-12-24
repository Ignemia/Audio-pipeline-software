// Equalizer plot: grid, removed regions, the two backend lines, points and tangent handles.
import { EQ_MAX_DB, EQ_MAX_HZ, EQ_MIN_HZ } from '../constants/eqLimits';
import { gainTag } from './eqGeometry';
import { formatHz } from './eqMath';
import { EQ_THEME, PLOT_POINT_FONT, PLOT_SMALL_FONT } from './eqTheme';
import { dbToY, handleEnd, slopeAt, xOfHz, type EqResponse } from './eqView';

export interface EqPoint { x: number; y: number; index: number }
export interface EqHandle extends EqPoint { side: number }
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
function drawGrid(ctx: CanvasRenderingContext2D, w: number, h: number): void {
  ctx.clearRect(0, 0, w, h); // the box has the background colour, and the spectrum lies behind
  ctx.lineWidth = 1;
  ctx.font = PLOT_SMALL_FONT;
  for (const db of GRID_DB) {
    ctx.strokeStyle = db === 0 ? EQ_THEME.gridZero : EQ_THEME.gridDb;
    line(ctx, 0, dbToY(db, h), w, dbToY(db, h));
    ctx.fillStyle = EQ_THEME.textMuted;
    ctx.fillText(`${db > 0 ? '+' : ''}${db}dB`, 4, dbToY(db, h) - 2);
  }
  ctx.strokeStyle = EQ_THEME.gridHz;
  for (const hz of GRID_HZ) {
    line(ctx, xOfHz(hz, w), 0, xOfHz(hz, w), h);
    ctx.fillStyle = EQ_THEME.textMuted;
    ctx.fillText(formatHz(hz), xOfHz(hz, w) + 3, h - 4);
  }
}

/** Shades every range the equalizer removes, up to the plot's edge at its ends. */
function drawRemoved(ctx: CanvasRenderingContext2D, response: EqResponse, w: number, h: number): void {
  ctx.fillStyle = EQ_THEME.removedFill;
  for (const range of response.removed) {
    const low = range.lowHz <= EQ_MIN_HZ ? 0 : xOfHz(range.lowHz, w);
    const high = range.highHz >= EQ_MAX_HZ ? w : xOfHz(range.highHz, w);
    ctx.fillRect(low, 0, high - low, h);
  }
}

/** One of the two backend lines. */
function drawResponseLine(
  ctx: CanvasRenderingContext2D, freqs: number[], values: number[], w: number, h: number, color: string, width: number
): void {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineJoin = 'round';
  ctx.beginPath();
  freqs.forEach((hz, i) => {
    const x = xOfHz(hz, w);
    const y = dbToY(Math.max(LINE_FLOOR_DB, values[i]), h);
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
function drawHandles(ctx: CanvasRenderingContext2D, inp: EqDrawInput, i: number, point: EqPoint, w: number, h: number): EqHandle[] {
  const hz = inp.frequencies[i];
  const slope = inp.slopeManual[i] ? inp.slopes[i] : slopeAt(inp.response, hz);
  return [-1, 1].map((side) => {
    const end = handleEnd(inp.frequencies, i, inp.gains[i], slope, side, h);
    const x = xOfHz(end.hz, w);
    const y = dbToY(end.db, h);
    ctx.strokeStyle = EQ_THEME.handleLine;
    ctx.lineWidth = 1.2;
    line(ctx, point.x, point.y, x, y);
    drawDot(ctx, x, y, EQ_THEME.textMuted, 3);
    return { x, y, index: i, side };
  });
}

/** A short text above the point, or below it at the top edge, kept inside the plot. */
function drawLabel(ctx: CanvasRenderingContext2D, point: EqPoint, text: string, w: number): void {
  ctx.font = PLOT_POINT_FONT;
  const width = ctx.measureText(text).width;
  const x = Math.max(4, Math.min(w - width - 4, point.x - width / 2));
  ctx.fillStyle = EQ_THEME.pointLabel;
  ctx.fillText(text, x, point.y < 24 ? point.y + 20 : point.y - 12);
}

/** Draws the whole plot and gives back where its points and handles are; null without a canvas. */
export function drawEqCanvas(canvas: HTMLCanvasElement | null, inp: EqDrawInput): EqDrawResult | null {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return null;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  canvas.width = w;
  canvas.height = h;
  drawGrid(ctx, w, h);
  if (inp.response) {
    drawRemoved(ctx, inp.response, w, h);
    drawResponseLine(ctx, inp.response.freqs, inp.response.actual, w, h, EQ_THEME.actualLine, 1);
    drawResponseLine(ctx, inp.response.freqs, inp.response.target, w, h, EQ_THEME.accent, 2.5);
  }
  const points = inp.frequencies.map((hz, i) => ({ x: xOfHz(hz, w), y: dbToY(inp.gains[i] ?? 0, h), index: i }));
  const handles = inp.showHandles ? points.flatMap((p, i) => drawHandles(ctx, inp, i, p, w, h)) : [];
  points.forEach((p, i) => {
    const tag = gainTag(inp.gains, i);
    const active = inp.hovered === i || inp.dragged === i;
    drawDot(ctx, p.x, p.y, tag ? EQ_THEME.danger : EQ_THEME.accentLight, active ? 6 : 4);
    if (tag) drawLabel(ctx, p, tag, w);
    if (inp.dragged === i) {
      drawLabel(ctx, { ...p, y: p.y - 11 }, `${formatHz(inp.frequencies[i])}  |  ${(inp.gains[i] ?? 0).toFixed(1)} dB`, w);
    }
  });
  return { points, handles };
}
