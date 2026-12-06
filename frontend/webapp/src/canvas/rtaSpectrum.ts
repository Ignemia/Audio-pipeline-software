export const RTA_BARS_PER_BAND = 8;
export const RTA_BAND_COUNT = 10;
export const TOTAL_RTA_BARS = RTA_BARS_PER_BAND * RTA_BAND_COUNT;

export function generateLogFrequencies(count: number): number[] {
  const out: number[] = [];
  const fMin = 31;
  const fMax = 16000;
  for (let i = 0; i < count; i++) {
    const t = count <= 1 ? 0.5 : i / (count - 1);
    const hz = fMin * Math.pow(fMax / fMin, t);
    out.push(hz >= 1000 ? Math.round(hz / 10) * 10 : Math.round(hz));
  }
  return out;
}

export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff = 85): void {
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  ctx.strokeStyle = 'rgba(255,255,255,0.06)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, h * 0.25);
  ctx.lineTo(w, h * 0.25);
  ctx.stroke();

  const fMin = 20;
  const fMax = 500;
  const fToX = (f: number): number =>
    (Math.log10(Math.max(fMin, Math.min(fMax, f)) / fMin) / Math.log10(fMax / fMin)) * w;

  ctx.beginPath();
  for (let px = 0; px <= w; px += 2) {
    const frac = px / w;
    const f = fMin * Math.pow(fMax / fMin, frac);
    const ratio = f / Math.max(20, cutoff);
    const mag = 1 / Math.sqrt(1 + Math.pow(1 / ratio, 6));
    const db = 20 * Math.log10(Math.max(0.01, mag));
    const clamped = Math.max(-24, Math.min(0, db));
    const py = h * 0.25 + (-clamped / 24) * (h * 0.65);
    if (px === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.strokeStyle = '#fbbf24';
  ctx.lineWidth = 2.2;
  ctx.stroke();

  const cutX = fToX(cutoff);
  ctx.strokeStyle = 'rgba(251, 191, 36, 0.45)';
  ctx.setLineDash([4, 3]);
  ctx.beginPath();
  ctx.moveTo(cutX, 0);
  ctx.lineTo(cutX, h);
  ctx.stroke();
  ctx.setLineDash([]);
}

export function drawEqResponseAndRta(
  canvas: HTMLCanvasElement | null,
  frequencies: number[],
  gains: number[],
  curveType: string,
  rtaLevels: number[],
  hoveredIdx: number | null
): Array<{ x: number; y: number; freq: number; gain: number }> {
  if (!canvas) return [];
  const dpr = window.devicePixelRatio || 1;
  const w = Math.max(200, canvas.clientWidth || 540);
  const h = Math.max(120, canvas.clientHeight || 200);
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }
  const ctx = canvas.getContext('2d');
  if (!ctx) return [];
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, w, h);

  const zeroY = h * 0.5;
  const fMin = 20;
  const fMax = 20000;
  const freqToX = (f: number): number =>
    (Math.log10(Math.max(fMin, Math.min(fMax, f)) / fMin) / Math.log10(fMax / fMin)) * w;
  const gainToY = (g: number): number => zeroY - (Math.max(-18, Math.min(18, g)) / 18) * (h * 0.42);

  // Horizontal dB grid
  ctx.strokeStyle = 'rgba(255,255,255,0.06)';
  ctx.lineWidth = 1;
  for (const db of [-12, -6, 0, 6, 12]) {
    const y = gainToY(db);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  // 80-bar RTA spectrum background
  const barW = w / TOTAL_RTA_BARS;
  for (let i = 0; i < TOTAL_RTA_BARS; i++) {
    const mag = Math.max(0, Math.min(1, rtaLevels[i] ?? 0.08));
    const bh = mag * (h * 0.72);
    ctx.fillStyle = i > 55 ? 'rgba(94, 114, 228, 0.32)' : 'rgba(56, 189, 248, 0.25)';
    ctx.fillRect(i * barW + 0.5, h - bh, Math.max(1, barW - 1.5), bh);
  }

  const pts = frequencies.map((freq, idx) => ({
    x: freqToX(freq),
    y: gainToY(gains[idx] ?? 0),
    freq,
    gain: gains[idx] ?? 0,
  }));

  if (pts.length > 0) {
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i];
      const p1 = pts[i + 1];
      if (curveType === 'stepped') {
        ctx.lineTo(p1.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      } else if (curveType === 'linear') {
        ctx.lineTo(p1.x, p1.y);
      } else {
        const cx = (p0.x + p1.x) * 0.5;
        ctx.bezierCurveTo(cx, p0.y, cx, p1.y, p1.x, p1.y);
      }
    }
    ctx.strokeStyle = '#7789f2';
    ctx.lineWidth = 2.4;
    ctx.stroke();

    for (let i = 0; i < pts.length; i++) {
      const pt = pts[i];
      const isHot = hoveredIdx === i;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, isHot ? 6.5 : 5, 0, Math.PI * 2);
      ctx.fillStyle = isHot ? '#38bdf8' : '#5e72e4';
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
  }
  ctx.restore();
  return pts;
}
