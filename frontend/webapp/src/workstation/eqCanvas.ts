// Faithful port of legacy mockup.js section 8: EQ RTA spectrum, curve tracing and control points.
import { formatHz, generateLogFrequencies } from './eqMath';

export const RTA_BARS_PER_BAND = 8;
export const RTA_BAND_COUNT = 10;
export const TOTAL_RTA_BARS = RTA_BARS_PER_BAND * RTA_BAND_COUNT;

// Module-level like the legacy globals: energies persist across popup openings.
const rtaEnergy = new Float32Array(TOTAL_RTA_BARS);
const rtaPeaks = new Float32Array(TOTAL_RTA_BARS);
let rtaTime = 0;

export interface EqPoint { x: number; y: number; gain: number; freq: number; originalIndex: number }
export interface EqGeometry { startX: number; totalBarsWidth: number; minLog: number; maxLog: number; zeroY: number; w: number; h: number }
export interface EqDrawInput {
  gains: number[];
  frequencies: number[] | undefined;
  curveType: string;
  adv: boolean;
  lockHorizontal: unknown;
  lockVertical: unknown;
  hovered: number;
  dragged: number;
}
export interface EqDrawResult { points: EqPoint[]; geometry: EqGeometry }

const MONO = 'Cascadia Code, Consolas, monospace';

export function stepRtaSimulation(): void {
  rtaTime += 0.045;
  const speechCadence = 0.5 + 0.5 * Math.sin(rtaTime * 1.7) * Math.sin(rtaTime * 0.65);
  for (let k = 0; k < TOTAL_RTA_BARS; k++) {
    const normFreq = k / TOTAL_RTA_BARS;
    const bodyProfile = Math.exp(-Math.pow((normFreq - 0.22) * 5.5, 2)) * 0.86;
    const formantProfile = Math.exp(-Math.pow((normFreq - 0.52) * 4.2, 2)) * 0.78;
    const airProfile = Math.exp(-Math.pow((normFreq - 0.8) * 5.0, 2)) * 0.42;
    const roomNoise = 0.07 + 0.04 * Math.sin(k * 4.1 + rtaTime * 3.5);
    const harmonics = 0.14 * Math.sin(k * 0.9 + rtaTime * 6.5) * Math.cos(k * 1.4 - rtaTime * 4.5);
    let target = (bodyProfile + formantProfile + airProfile) * speechCadence + roomNoise + harmonics;
    target = Math.max(0.04, Math.min(0.94, target));
    rtaEnergy[k] += (target - rtaEnergy[k]) * (target > rtaEnergy[k] ? 0.35 : 0.07);
    rtaPeaks[k] = rtaEnergy[k] > rtaPeaks[k] ? rtaEnergy[k] : Math.max(0, rtaPeaks[k] - 0.006);
  }
}

type Pt = { x: number; y: number };

function traceBspline(ctx: CanvasRenderingContext2D, pts: Pt[]): void {
  const n = pts.length;
  const ext = [{ x: pts[0].x - (pts[1].x - pts[0].x), y: pts[0].y }, ...pts, { x: pts[n - 1].x + (pts[n - 1].x - pts[n - 2].x), y: pts[n - 1].y }];
  const steps = 14;
  for (let i = 0; i < ext.length - 3; i++) {
    const [p0, p1, p2, p3] = [ext[i], ext[i + 1], ext[i + 2], ext[i + 3]];
    for (let s = 1; s <= steps; s++) {
      const t = s / steps;
      const t2 = t * t;
      const t3 = t2 * t;
      const b0 = (1 - 3 * t + 3 * t2 - t3) / 6;
      const b1 = (4 - 6 * t2 + 3 * t3) / 6;
      const b2 = (1 + 3 * t + 3 * t2 - 3 * t3) / 6;
      const b3 = t3 / 6;
      ctx.lineTo(b0 * p0.x + b1 * p1.x + b2 * p2.x + b3 * p3.x, b0 * p0.y + b1 * p1.y + b2 * p2.y + b3 * p3.y);
    }
  }
}

function tracePchip(ctx: CanvasRenderingContext2D, pts: Pt[]): void {
  const n = pts.length;
  const h: number[] = [];
  const delta: number[] = [];
  for (let i = 0; i < n - 1; i++) {
    h[i] = pts[i + 1].x - pts[i].x;
    delta[i] = h[i] !== 0 ? (pts[i + 1].y - pts[i].y) / h[i] : 0;
  }
  const d: number[] = new Array<number>(n).fill(0);
  for (let i = 1; i < n - 1; i++) {
    if (delta[i - 1] * delta[i] <= 0) d[i] = 0;
    else {
      const w1 = 2 * h[i] + h[i - 1];
      const w2 = h[i] + 2 * h[i - 1];
      d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i]);
    }
  }
  if (n >= 3) {
    d[0] = ((2 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1]);
    if (d[0] * delta[0] <= 0) d[0] = 0;
    else if (delta[0] * delta[1] <= 0 && Math.abs(d[0]) > Math.abs(3 * delta[0])) d[0] = 3 * delta[0];
    const last = n - 1;
    d[last] = ((2 * h[last - 1] + h[last - 2]) * delta[last - 1] - h[last - 1] * delta[last - 2]) / (h[last - 1] + h[last - 2]);
    if (d[last] * delta[last - 1] <= 0) d[last] = 0;
    else if (delta[last - 1] * delta[last - 2] <= 0 && Math.abs(d[last]) > Math.abs(3 * delta[last - 1])) d[last] = 3 * delta[last - 1];
  } else {
    d[0] = delta[0];
    d[1] = delta[0];
  }
  for (let i = 0; i < n - 1; i++) {
    const dx = h[i] / 3;
    ctx.bezierCurveTo(pts[i].x + dx, pts[i].y + d[i] * dx, pts[i + 1].x - dx, pts[i + 1].y - d[i + 1] * dx, pts[i + 1].x, pts[i + 1].y);
  }
}

function traceCatmullRom(ctx: CanvasRenderingContext2D, pts: Pt[]): void {
  const n = pts.length;
  for (let i = 0; i < n - 1; i++) {
    const p0 = i > 0 ? pts[i - 1] : { x: pts[0].x - (pts[1].x - pts[0].x), y: pts[0].y };
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = i < n - 2 ? pts[i + 2] : { x: pts[i + 1].x + (pts[i + 1].x - pts[i].x), y: pts[i + 1].y };
    ctx.bezierCurveTo(p1.x + (p2.x - p0.x) / 6, p1.y + (p2.y - p0.y) / 6, p2.x - (p3.x - p1.x) / 6, p2.y - (p3.y - p1.y) / 6, p2.x, p2.y);
  }
}

export function traceEqCurve(ctx: CanvasRenderingContext2D, pts: Pt[], curveType: string, w: number): void {
  if (!pts || pts.length === 0) return;
  ctx.moveTo(0, pts[0].y);
  if (pts.length === 1) {
    ctx.lineTo(w, pts[0].y);
    return;
  }
  const n = pts.length;
  ctx.lineTo(pts[0].x, pts[0].y);
  if (curveType === 'polyline') for (let i = 1; i < n; i++) ctx.lineTo(pts[i].x, pts[i].y);
  else if (curveType === 'bspline') traceBspline(ctx, pts);
  else if (curveType === 'pchip') tracePchip(ctx, pts);
  else traceCatmullRom(ctx, pts);
  ctx.lineTo(w, pts[n - 1].y);
}

export function getEqGainAtFreq(targetF: number, freqs: number[], gains: number[], curveType = 'bezier'): number {
  if (!freqs || !gains || freqs.length === 0 || gains.length === 0) return 0;
  const n = Math.min(freqs.length, gains.length);
  if (n === 1) return gains[0];
  const pairs: Array<{ f: number; g: number }> = [];
  for (let i = 0; i < n; i++) pairs.push({ f: freqs[i], g: gains[i] !== undefined ? gains[i] : 0 });
  pairs.sort((a, b) => a.f - b.f);
  if (targetF <= pairs[0].f) return pairs[0].g <= -14.8 ? -24 : pairs[0].g;
  if (targetF >= pairs[n - 1].f) return pairs[n - 1].g;
  let j = 0;
  for (let i = 0; i < n - 1; i++) {
    if (targetF >= pairs[i].f && targetF <= pairs[i + 1].f) {
      j = i;
      break;
    }
  }
  const logF0 = Math.log10(pairs[j].f);
  const logF1 = Math.log10(pairs[j + 1].f);
  const t = logF1 > logF0 ? (Math.log10(targetF) - logF0) / (logF1 - logF0) : 0;
  if (curveType === 'polyline') return pairs[j].g + t * (pairs[j + 1].g - pairs[j].g);
  const t2 = t * t;
  const t3 = t2 * t;
  if (curveType === 'pchip') {
    const g0 = j > 0 ? pairs[j - 1].g : pairs[0].g;
    const g1 = pairs[j].g;
    const g2 = pairs[j + 1].g;
    const g3 = j < n - 2 ? pairs[j + 2].g : pairs[n - 1].g;
    const d1 = (g2 - g0) / 2;
    const d2 = (g3 - g1) / 2;
    const s = g2 - g1;
    const m1 = s * d1 <= 0 ? 0 : d1;
    const m2 = s * d2 <= 0 ? 0 : d2;
    return (2 * t3 - 3 * t2 + 1) * g1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * g2 + (t3 - t2) * m2;
  }
  const p0 = j > 0 ? pairs[j - 1].g : pairs[0].g - (pairs[1].g - pairs[0].g);
  const p1 = pairs[j].g;
  const p2 = pairs[j + 1].g;
  const p3 = j < n - 2 ? pairs[j + 2].g : pairs[n - 1].g + (pairs[n - 1].g - pairs[n - 2].g);
  return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}

function drawGrid(ctx: CanvasRenderingContext2D, w: number, h: number, zeroY: number): void {
  ctx.fillStyle = '#07090f';
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#181f2c';
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 4]);
  [-10, -5, 5, 10].forEach((db) => {
    const y = zeroY - (db / 15) * (h * 0.38);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
    ctx.fillStyle = '#3a4459';
    ctx.font = `8.5px ${MONO}`;
    ctx.fillText(`${db > 0 ? '+' : ''}${db}dB`, 6, y - 2);
  });
  ctx.strokeStyle = '#263145';
  ctx.lineWidth = 1.2;
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.moveTo(0, zeroY);
  ctx.lineTo(w, zeroY);
  ctx.stroke();
  ctx.fillStyle = '#54627d';
  ctx.font = `bold 8.5px ${MONO}`;
  ctx.fillText('0 dB', 6, zeroY - 3);
}

function drawRtaBars(ctx: CanvasRenderingContext2D, g: EqGeometry, barW: number, gap: number, freqs: number[], gains: number[], curveType: string): void {
  const { h, startX, minLog, maxLog } = g;
  for (let k = 0; k < TOTAL_RTA_BARS; k++) {
    const bx = startX + k * (barW + gap);
    const barFreq = Math.pow(10, minLog + ((k + 0.5) / TOTAL_RTA_BARS) * (maxLog - minLog));
    const eqGainDb = getEqGainAtFreq(barFreq, freqs, gains, curveType);
    const eqMultiplier = eqGainDb <= -14.8 ? 0.05 : Math.pow(10, eqGainDb / 32);
    const filteredEnergy = Math.max(0.012, Math.min(0.96, (rtaEnergy[k] || 0.05) * eqMultiplier));
    const barH = Math.max(2, filteredEnergy * (h * 0.7));
    const by = h - 6 - barH;
    const barGrad = ctx.createLinearGradient(0, by + barH, 0, by);
    barGrad.addColorStop(0, 'rgba(38, 52, 74, 0.14)');
    barGrad.addColorStop(0.5, 'rgba(54, 78, 110, 0.30)');
    barGrad.addColorStop(1, 'rgba(74, 110, 150, 0.48)');
    ctx.fillStyle = barGrad;
    ctx.fillRect(bx, by, barW, barH);
    const filteredPeak = Math.max(0.018, Math.min(0.98, (rtaPeaks[k] || 0.05) * eqMultiplier));
    ctx.fillStyle = 'rgba(105, 145, 190, 0.45)';
    ctx.fillRect(bx, h - 6 - Math.max(2, filteredPeak * (h * 0.7)), barW, 1);
  }
}

function drawCurve(ctx: CanvasRenderingContext2D, pts: EqPoint[], curveType: string, w: number, zeroY: number): void {
  if (pts.length < 2) return;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(0, zeroY);
  traceEqCurve(ctx, pts, curveType, w);
  ctx.lineTo(w, zeroY);
  ctx.closePath();
  ctx.fillStyle = 'rgba(94, 114, 228, 0.12)';
  ctx.fill();
  ctx.restore();
  ctx.save();
  ctx.strokeStyle = '#5e72e4';
  ctx.lineWidth = 2.5;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.shadowColor = 'rgba(94, 114, 228, 0.6)';
  ctx.shadowBlur = 8;
  ctx.beginPath();
  traceEqCurve(ctx, pts, curveType, w);
  ctx.stroke();
  ctx.restore();
}

export function drawEqCanvas(canvas: HTMLCanvasElement | null, inp: EqDrawInput): EqDrawResult | null {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return null;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  canvas.width = w;
  canvas.height = h;
  const zeroY = h * 0.5;
  drawGrid(ctx, w, h, zeroY);

  const gap = 2;
  const barW = Math.max(2.5, Math.floor((w - 24 - (TOTAL_RTA_BARS - 1) * gap) / TOTAL_RTA_BARS));
  const totalBarsWidth = TOTAL_RTA_BARS * barW + (TOTAL_RTA_BARS - 1) * gap;
  const startX = (w - totalBarsWidth) / 2;
  const minLog = Math.log10(20);
  const maxLog = Math.log10(20000);
  const geometry: EqGeometry = { startX, totalBarsWidth, minLog, maxLog, zeroY, w, h };

  ctx.strokeStyle = '#141a27';
  ctx.setLineDash([2, 3]);
  [63, 125, 250, 500, 1000, 2000, 4000, 8000].forEach((refF) => {
    const sepX = startX + ((Math.log10(refF) - minLog) / (maxLog - minLog)) * totalBarsWidth;
    ctx.beginPath();
    ctx.moveTo(sepX, 0);
    ctx.lineTo(sepX, h);
    ctx.stroke();
  });
  ctx.setLineDash([]);

  const bandCount = inp.gains.length;
  const freqs = inp.frequencies && inp.frequencies.length === bandCount ? inp.frequencies : generateLogFrequencies(bandCount);
  const points: EqPoint[] = [];
  for (let i = 0; i < bandCount; i++) {
    const f = freqs[i] || 1000;
    const gain = inp.gains[i] !== undefined ? inp.gains[i] : 0;
    const norm = (Math.log10(Math.max(20, Math.min(20000, f))) - minLog) / (maxLog - minLog);
    points.push({ x: startX + norm * totalBarsWidth, y: zeroY - (gain / 15) * (h * 0.38), gain, freq: f, originalIndex: i });
  }
  const sorted = points.slice().sort((a, b) => a.x - b.x);
  drawRtaBars(ctx, geometry, barW, gap, freqs, inp.gains, inp.curveType);
  drawCurve(ctx, sorted, inp.curveType, w, zeroY);
  const canMoveH = inp.adv && inp.lockHorizontal === false;
  const canMoveV = !inp.lockVertical;
  points.forEach((pt) => drawControlPoint(ctx, pt, inp, geometry, freqs, bandCount, canMoveH, canMoveV));
  return { points, geometry };
}

function drawDragRails(ctx: CanvasRenderingContext2D, pt: EqPoint, g: EqGeometry, freqs: number[], canMoveH: boolean): void {
  ctx.save();
  if (canMoveH) {
    const idx = pt.originalIndex;
    const n = freqs.length;
    let fMin = idx > 0 ? Math.round(freqs[idx - 1] * 1.05 + 1) : 20;
    const fMax = idx < n - 1 ? Math.round(freqs[idx + 1] * 0.95 - 1) : 20000;
    if (fMin >= fMax) fMin = fMax;
    const xMin = g.startX + ((Math.log10(Math.max(20, fMin)) - g.minLog) / (g.maxLog - g.minLog)) * g.totalBarsWidth;
    const xMax = g.startX + ((Math.log10(Math.min(20000, fMax)) - g.minLog) / (g.maxLog - g.minLog)) * g.totalBarsWidth;
    ctx.strokeStyle = 'rgba(45, 206, 137, 0.45)';
    ctx.setLineDash([3, 3]);
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(xMin, pt.y);
    ctx.lineTo(xMax, pt.y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.strokeStyle = '#2dce89';
    ctx.beginPath();
    ctx.moveTo(xMin, pt.y - 4);
    ctx.lineTo(xMin, pt.y + 4);
    ctx.moveTo(xMax, pt.y - 4);
    ctx.lineTo(xMax, pt.y + 4);
    ctx.stroke();
  } else {
    ctx.strokeStyle = 'rgba(251, 99, 64, 0.4)';
    ctx.setLineDash([2, 3]);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(pt.x, 0);
    ctx.lineTo(pt.x, g.h);
    ctx.stroke();
  }
  ctx.restore();
}

function drawDot(ctx: CanvasRenderingContext2D, pt: EqPoint, fill: string, glow: string, blur: number, r: number, inner: number): void {
  ctx.fillStyle = fill;
  ctx.shadowColor = glow;
  ctx.shadowBlur = blur;
  ctx.beginPath();
  ctx.arc(pt.x, pt.y, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#ffffff';
  ctx.beginPath();
  ctx.arc(pt.x, pt.y, inner, 0, Math.PI * 2);
  ctx.fill();
}

function drawDragHud(ctx: CanvasRenderingContext2D, pt: EqPoint, w: number, canMoveH: boolean, canMoveV: boolean): void {
  const accent = canMoveH ? '#2dce89' : '#fb6340';
  ctx.save();
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2.2;
  ctx.shadowColor = accent;
  ctx.shadowBlur = 8;
  ctx.beginPath();
  ctx.arc(pt.x, pt.y, 9, 0, Math.PI * 2);
  ctx.stroke();
  const hudText = `${!canMoveH ? '🔒 ' : ''}${formatHz(pt.freq)}  |  ${!canMoveV ? '🔒 ' : ''}${pt.gain > 0 ? '+' : ''}${pt.gain.toFixed(1)} dB`;
  ctx.font = `bold 9.5px ${MONO}`;
  const pillW = ctx.measureText(hudText).width + 14;
  const pillH = 19;
  let pillX = pt.x - pillW / 2;
  let pillY = pt.y - 25;
  if (pillX < 6) pillX = 6;
  if (pillX + pillW > w - 6) pillX = w - 6 - pillW;
  if (pillY < 6) pillY = pt.y + 14;
  ctx.fillStyle = 'rgba(10, 14, 25, 0.94)';
  ctx.strokeStyle = accent;
  ctx.lineWidth = 1.2;
  ctx.shadowColor = 'rgba(0, 0, 0, 0.7)';
  ctx.shadowBlur = 6;
  ctx.beginPath();
  if (typeof ctx.roundRect === 'function') ctx.roundRect(pillX, pillY, pillW, pillH, 4);
  else ctx.rect(pillX, pillY, pillW, pillH);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#ffffff';
  ctx.shadowBlur = 0;
  ctx.fillText(hudText, pillX + 7, pillY + 13);
  ctx.restore();
}

function drawControlPoint(
  ctx: CanvasRenderingContext2D, pt: EqPoint, inp: EqDrawInput, g: EqGeometry, freqs: number[],
  bandCount: number, canMoveH: boolean, canMoveV: boolean
): void {
  const isLow = pt.gain <= -15;
  const isHigh = pt.gain >= 15;
  const isHovered = inp.hovered === pt.originalIndex;
  const isDragged = inp.dragged === pt.originalIndex;
  if (isDragged && inp.frequencies) drawDragRails(ctx, pt, g, freqs, canMoveH);
  ctx.save();
  if (isLow || isHigh) {
    drawDot(ctx, pt, '#f5365c', '#f5365c', 10, 5.5, 2);
    ctx.font = `bold 9px ${MONO}`;
    ctx.fillStyle = '#f5365c';
    ctx.fillText(isLow ? 'LP' : 'HP', pt.x - 5.5, isLow ? pt.y - 10 : pt.y + 16);
  } else {
    drawDot(ctx, pt, '#7789f2', 'rgba(94, 114, 228, 0.4)', 5, 3.5, 1.5);
    if (bandCount <= 16 && !isDragged) {
      ctx.fillStyle = '#4c5972';
      ctx.font = `8px ${MONO}`;
      const lbl = formatHz(pt.freq);
      ctx.fillText(lbl, pt.x - lbl.length * 2.5, pt.y > g.zeroY ? pt.y + 12 : pt.y - 6);
    }
  }
  ctx.restore();
  if (isHovered && !isDragged) {
    ctx.save();
    ctx.strokeStyle = 'rgba(94, 114, 228, 0.85)';
    ctx.lineWidth = 1.8;
    ctx.shadowColor = '#5e72e4';
    ctx.shadowBlur = 6;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 8, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }
  if (isDragged) drawDragHud(ctx, pt, g.w, canMoveH, canMoveV);
}

export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff = 85): void {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  canvas.width = w;
  canvas.height = h;
  ctx.fillStyle = '#090b10';
  ctx.fillRect(0, 0, w, h);
  const cx = (cutoff / 300) * (w * 0.7) + 20;
  ctx.strokeStyle = '#2dce89';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(0, h - 8);
  ctx.quadraticCurveTo(cx - 20, h - 10, cx, 30);
  ctx.lineTo(w, 30);
  ctx.stroke();
  ctx.strokeStyle = 'rgba(45, 206, 137, 0.4)';
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(cx, 0);
  ctx.lineTo(cx, h);
  ctx.stroke();
}
