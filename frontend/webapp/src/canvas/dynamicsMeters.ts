export function drawCompressorTransfer(
  canvas: HTMLCanvasElement | null,
  threshDb: number,
  ratio: number,
  kneeDb: number,
  inputDb = -24
): void {
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  ctx.strokeStyle = 'rgba(255,255,255,0.08)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, h);
  ctx.lineTo(w, 0);
  ctx.stroke();

  const dbToPx = (db: number): { x: number; y: number } => {
    const norm = Math.max(0, Math.min(1, (db + 60) / 60));
    return { x: norm * w, y: (1 - norm) * h };
  };

  ctx.beginPath();
  for (let db = -60; db <= 0; db += 1) {
    let outDb = db;
    const halfKnee = Math.max(0, kneeDb) * 0.5;
    if (db > threshDb + halfKnee) {
      outDb = threshDb + (db - threshDb) / Math.max(1, ratio);
    } else if (halfKnee > 0 && db > threshDb - halfKnee) {
      const delta = db - threshDb + halfKnee;
      outDb = db + ((1 / Math.max(1, ratio) - 1) * delta * delta) / (2 * kneeDb);
    }
    const pt = dbToPx(outDb);
    pt.x = dbToPx(db).x;
    if (db === -60) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  }
  ctx.strokeStyle = '#fb6340';
  ctx.lineWidth = 2.2;
  ctx.stroke();

  const dotX = dbToPx(inputDb).x;
  ctx.fillStyle = '#38bdf8';
  ctx.beginPath();
  ctx.arc(dotX, dbToPx(Math.min(inputDb, threshDb + (inputDb - threshDb) / Math.max(1, ratio))).y, 4, 0, Math.PI * 2);
  ctx.fill();
}

export function drawWaveformCanvas(
  canvas: HTMLCanvasElement | null,
  audioBuffer: AudioBuffer | null,
  progressRatio: number,
  strokeColor: string,
  fillColor: string
): boolean {
  if (!canvas) return false;
  const dpr = window.devicePixelRatio || 1;
  const width = Math.max(1, Math.floor(canvas.clientWidth || 640));
  const height = Math.max(1, Math.floor(canvas.clientHeight || 160));
  if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
    canvas.width = width * dpr;
    canvas.height = height * dpr;
  }
  const ctx = canvas.getContext('2d');
  if (!ctx) return false;
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, width, height);

  ctx.strokeStyle = 'rgba(255, 255, 255, 0.06)';
  ctx.lineWidth = 1;
  for (const frac of [0.25, 0.5, 0.75]) {
    const y = Math.round(height * frac) + 0.5;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }

  const midY = height * 0.5;
  if (audioBuffer && audioBuffer.length > 0) {
    const data = audioBuffer.getChannelData(0);
    const step = Math.max(1, Math.floor(data.length / width));
    ctx.beginPath();
    for (let x = 0; x < width; x++) {
      const start = x * step;
      const end = Math.min(data.length, start + step);
      let minVal = 1.0;
      let maxVal = -1.0;
      for (let i = start; i < end; i++) {
        const s = data[i];
        if (s < minVal) minVal = s;
        if (s > maxVal) maxVal = s;
      }
      if (minVal > maxVal) {
        minVal = 0;
        maxVal = 0;
      }
      const yTop = midY - maxVal * (height * 0.44);
      const yBot = midY - minVal * (height * 0.44);
      ctx.moveTo(x + 0.5, yTop);
      ctx.lineTo(x + 0.5, Math.max(yTop + 1, yBot));
    }
    ctx.strokeStyle = strokeColor;
    ctx.lineWidth = 1.1;
    ctx.stroke();

    const playX = Math.max(0, Math.min(width, progressRatio * width));
    if (playX > 0) {
      ctx.fillStyle = fillColor;
      ctx.fillRect(0, 0, playX, height);
    }
    ctx.strokeStyle = '#f43f5e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(playX, 0);
    ctx.lineTo(playX, height);
    ctx.stroke();
  }
  ctx.restore();
  return true;
}
