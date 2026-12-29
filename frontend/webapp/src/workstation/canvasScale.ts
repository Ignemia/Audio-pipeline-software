// Sharp lines on a scaled screen: a canvas has one pixel per screen pixel and is drawn in CSS pixels.

/** Size the canvas for the scaling of the screen (125 %, 150 %) and draw on it in CSS pixels. */
export function scaleCanvas(canvas: HTMLCanvasElement, ctx: CanvasRenderingContext2D, width: number, height: number): void {
  const ratio = globalThis.devicePixelRatio || 1;
  const deviceWidth = Math.round(width * ratio);
  const deviceHeight = Math.round(height * ratio);
  // Setting a size clears the canvas, so it is set only when it changes.
  if (canvas.width !== deviceWidth) canvas.width = deviceWidth;
  if (canvas.height !== deviceHeight) canvas.height = deviceHeight;
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
}
