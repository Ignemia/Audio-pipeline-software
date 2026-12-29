// High-pass popup curve: the response of the filter with the current settings.
import { HpfUiConstants, type HpfSlope } from '../constants/hpfUiConstants.ts';
import { HPF_THEME } from '../constants/eqTheme.ts';
import { scaleCanvas } from './canvasScale.ts';
import { hpfGainDb } from './hpfResponse.ts';
import { logRatio, logValue } from './logScale.ts';

/** Draw the response of the high-pass over a logarithmic frequency axis. */
export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff: number, slope: HpfSlope, qFactor: number): void {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return;
  const width = parent.clientWidth;
  const height = parent.clientHeight;
  scaleCanvas(canvas, ctx, width, height);
  ctx.fillStyle = HPF_THEME.background;
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = HPF_THEME.curve;
  ctx.lineWidth = HpfUiConstants.CURVE_LINE_PX;
  ctx.beginPath();
  for (let x = 0; x <= width; x++) {
    const frequency = logValue(x / width, HpfUiConstants.PLOT_MIN_HZ, HpfUiConstants.PLOT_MAX_HZ);
    const gain = hpfGainDb(frequency, cutoff, slope, qFactor);
    const y = ((HpfUiConstants.PLOT_TOP_DB - gain) / (HpfUiConstants.PLOT_TOP_DB - HpfUiConstants.PLOT_BOTTOM_DB)) * height;
    ctx.lineTo(x, y);
  }
  ctx.stroke();
  const cutoffX = logRatio(cutoff, HpfUiConstants.PLOT_MIN_HZ, HpfUiConstants.PLOT_MAX_HZ) * width;
  ctx.strokeStyle = HPF_THEME.cutoffLine;
  ctx.setLineDash([HpfUiConstants.CUTOFF_DASH_PX, HpfUiConstants.CUTOFF_DASH_PX]);
  ctx.beginPath();
  ctx.moveTo(cutoffX, 0);
  ctx.lineTo(cutoffX, height);
  ctx.stroke();
}
