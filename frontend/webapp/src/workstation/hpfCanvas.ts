// High-pass popup curve sketch.
import { HpfUiConstants } from '../constants/dspUiConstants.ts';
import { HPF_THEME } from '../constants/eqTheme.ts';

/** Draw the sketch of the high-pass for this cutoff. */
export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff = HpfUiConstants.DEFAULT_CUTOFF_HZ): void {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  canvas.width = w;
  canvas.height = h;
  ctx.fillStyle = HPF_THEME.background;
  ctx.fillRect(0, 0, w, h);
  const cx = (cutoff / HpfUiConstants.MAX_CUTOFF_HZ) * (w * HpfUiConstants.CURVE_WIDTH_SHARE) + HpfUiConstants.CURVE_LEFT_PX;
  const top = HpfUiConstants.PASS_BAND_TOP_PX;
  ctx.strokeStyle = HPF_THEME.curve;
  ctx.lineWidth = HpfUiConstants.CURVE_LINE_PX;
  ctx.beginPath();
  ctx.moveTo(0, h - HpfUiConstants.STOP_BAND_BOTTOM_PX);
  ctx.quadraticCurveTo(cx - HpfUiConstants.KNEE_WIDTH_PX, h - HpfUiConstants.KNEE_BOTTOM_PX, cx, top);
  ctx.lineTo(w, top);
  ctx.stroke();
  ctx.strokeStyle = HPF_THEME.cutoffLine;
  ctx.setLineDash([HpfUiConstants.CUTOFF_DASH_PX, HpfUiConstants.CUTOFF_DASH_PX]);
  ctx.beginPath();
  ctx.moveTo(cx, 0);
  ctx.lineTo(cx, h);
  ctx.stroke();
}
