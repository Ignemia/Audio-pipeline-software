// Equalizer plot: grid, removed regions, the two backend lines, points and tangent handles.
import { gainTag } from './eqGeometry';
import { formatHz } from './eqMath';
import { dbToY, hzToRatio, slopeAt, type EqResponse } from './eqView';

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

const MONO = 'Cascadia Code, Consolas, monospace';
const HANDLE_OCTAVES = 0.3;
const GRID_DB = [-18, -12, -6, 0, 6, 12, 18];
const GRID_HZ = [50, 100, 200, 500, 1000, 2000, 5000, 10000];

export const PLOT_MARGIN = 12;

export function xOfHz(hz: number, width: number): number {
  return PLOT_MARGIN + hzToRatio(hz) * (width - 2 * PLOT_MARGIN);
}

function line(ctx: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number): void {
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.stroke();
}

function drawGrid(ctx: CanvasRenderingContext2D, w: number, h: number): void {
  ctx.fillStyle = '#07090f';
  ctx.fillRect(0, 0, w, h);
  ctx.lineWidth = 1;
  ctx.font = `8.5px ${MONO}`;
  for (const db of GRID_DB) {
    ctx.strokeStyle = db === 0 ? '#263145' : '#181f2c';
    line(ctx, 0, dbToY(db, h), w, dbToY(db, h));
    ctx.fillStyle = '#54627d';
    ctx.fillText(`${db > 0 ? '+' : ''}${db}dB`, 4, dbToY(db, h) - 2);
  }
  ctx.strokeStyle = '#141a27';
  for (const hz of GRID_HZ) {
    line(ctx, xOfHz(hz, w), 0, xOfHz(hz, w), h);
    ctx.fillStyle = '#3a4459';
    ctx.fillText(formatHz(hz), xOfHz(hz, w) + 3, h - 4);
  }
}

function drawRemoved(ctx: CanvasRenderingContext2D, response: EqResponse, w: number, h: number): void {
  ctx.fillStyle = 'rgba(245, 54, 92, 0.14)';
  for (const r of response.removed) {
    const low = r.lowHz <= 20 ? 0 : xOfHz(r.lowHz, w);
    const high = r.highHz >= 20000 ? w : xOfHz(r.highHz, w);
    ctx.fillRect(low, 0, high - low, h);
  }
}

function drawResponseLine(
  ctx: CanvasRenderingContext2D, freqs: number[], values: number[], w: number, h: number, color: string, width: number
): void {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineJoin = 'round';
  ctx.beginPath();
  freqs.forEach((hz, i) => {
    const x = xOfHz(hz, w);
    const y = dbToY(Math.max(-30, values[i]), h);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
}

function drawDot(ctx: CanvasRenderingContext2D, x: number, y: number, fill: string, radius: number): void {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
}

function drawHandles(ctx: CanvasRenderingContext2D, inp: EqDrawInput, i: number, point: EqPoint, w: number, h: number): EqHandle[] {
  const hz = inp.frequencies[i];
  const slope = inp.slopeManual[i] ? inp.slopes[i] : slopeAt(inp.response, hz);
  return [-1, 1].map((side) => {
    const x = xOfHz(hz * Math.pow(2, side * HANDLE_OCTAVES), w);
    const y = dbToY(inp.gains[i] + side * HANDLE_OCTAVES * slope, h);
    ctx.strokeStyle = 'rgba(138, 150, 168, 0.6)';
    ctx.lineWidth = 1.2;
    line(ctx, point.x, point.y, x, y);
    drawDot(ctx, x, y, '#8a96a8', 3);
    return { x, y, index: i, side };
  });
}

function drawLabel(ctx: CanvasRenderingContext2D, point: EqPoint, text: string, w: number): void {
  ctx.font = `bold 9.5px ${MONO}`;
  const width = ctx.measureText(text).width;
  const x = Math.max(4, Math.min(w - width - 4, point.x - width / 2));
  ctx.fillStyle = '#ffffff';
  ctx.fillText(text, x, point.y < 24 ? point.y + 20 : point.y - 12);
}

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
    drawResponseLine(ctx, inp.response.freqs, inp.response.actual, w, h, 'rgba(45, 206, 137, 0.8)', 1);
    drawResponseLine(ctx, inp.response.freqs, inp.response.target, w, h, '#5e72e4', 2.5);
  }
  const points = inp.frequencies.map((hz, i) => ({ x: xOfHz(hz, w), y: dbToY(inp.gains[i] ?? 0, h), index: i }));
  const handles = inp.showHandles ? points.flatMap((p, i) => drawHandles(ctx, inp, i, p, w, h)) : [];
  points.forEach((p, i) => {
    const tag = gainTag(inp.gains, i);
    const active = inp.hovered === i || inp.dragged === i;
    drawDot(ctx, p.x, p.y, tag ? '#f5365c' : '#7789f2', active ? 6 : 4);
    if (tag) drawLabel(ctx, p, tag, w);
    if (inp.dragged === i) {
      drawLabel(ctx, { ...p, y: p.y - 11 }, `${formatHz(inp.frequencies[i])}  |  ${(inp.gains[i] ?? 0).toFixed(1)} dB`, w);
    }
  });
  return { points, handles };
}
