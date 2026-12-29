// A canvas of the page of mountComponent.ts with a size, that notes the lines drawn on it.
import { nextTick } from 'vue';
import { fireResize, type PageNode } from './mountComponent.ts';

/** One line: its colour and its points. */
export interface DrawnLine {
  color: string;
  points: [number, number][];
}

export interface PageCanvas {
  canvas: PageNode;
  /** The lines of the picture that is shown now. */
  lines: DrawnLine[];
  /** How often it was drawn. */
  drawings: () => number;
}

/** Give a canvas and the box around it this size, and draw it for the first time. */
export async function sizeCanvas(canvas: PageNode, width: number, height: number): Promise<PageCanvas> {
  const lines: DrawnLine[] = [];
  let points: [number, number][] = [];
  let drawings = 0;
  const own = {
    strokeStyle: '',
    beginPath: () => void (points = []),
    moveTo: (x: number, y: number) => void points.push([x, y]),
    lineTo: (x: number, y: number) => void points.push([x, y]),
    stroke: () => void lines.push({ color: own.strokeStyle, points }),
    measureText: () => ({ width: 0 }),
    // Every picture starts with the scaling of the screen.
    setTransform: () => {
      lines.length = 0;
      drawings++;
    },
  };
  // Everything else a picture calls draws no line.
  const context = new Proxy(own, { get: (target, name) => (name in target ? target[name as keyof typeof own] : () => {}) });
  const box = canvas.parent as PageNode;
  for (const node of [canvas, box]) Object.assign(node, { clientWidth: width, clientHeight: height });
  Object.assign(canvas, {
    getContext: () => context,
    setPointerCapture: () => {},
    getBoundingClientRect: () => ({ left: 0, top: 0, right: width, bottom: height, width, height }),
  });
  fireResize(box);
  await nextTick();
  return { canvas, lines, drawings: () => drawings };
}
