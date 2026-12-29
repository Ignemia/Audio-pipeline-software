// One drag by the pointer: move, drop or cancel, and the distance that tells a drag from a click.
import { DRAG_THRESHOLD_PX } from '../constants/canvasConstants';

/** How far the pointer is from where it went down. */
export interface DragOffset {
  dx: number;
  dy: number;
  /** True from the first move that is further than a click makes. */
  hasMoved: boolean;
}

/** What a drag does with the pointer. */
export interface PointerDragHandlers {
  onMove(ev: PointerEvent, offset: DragOffset): void;
  onDrop(ev: PointerEvent, hasMoved: boolean): void;
  onCancel(hasMoved: boolean): void;
}

/** Runs one drag at a time. */
export interface DragSlot {
  /** Follow the pointer; a drag that still runs is cancelled. */
  start(ev: PointerEvent, handlers: PointerDragHandlers): void;
  /** Cancel a running drag. */
  stop(): void;
}

/** Follow the pointer that went down with `start`; the returned function cancels a running drag. */
function startPointerDrag(start: PointerEvent, { onMove, onDrop, onCancel }: PointerDragHandlers): () => void {
  let hasMoved = false;
  let isOver = false;
  /** Report how far the pointer has moved. */
  const move = (ev: PointerEvent): void => {
    const dx = ev.clientX - start.clientX;
    const dy = ev.clientY - start.clientY;
    hasMoved = hasMoved || Math.hypot(dx, dy) > DRAG_THRESHOLD_PX;
    onMove(ev, { dx, dy, hasMoved });
  };
  /** Stop listening; false when the drag had ended before. */
  const finish = (): boolean => {
    if (isOver) return false;
    isOver = true;
    window.removeEventListener('pointermove', move);
    window.removeEventListener('pointerup', drop);
    window.removeEventListener('pointercancel', cancel);
    return true;
  };
  /** The pointer was released: the drag ends where it is. */
  const drop = (ev: PointerEvent): void => {
    if (finish()) onDrop(ev, hasMoved);
  };
  /** End the drag without a drop. */
  const cancel = (): void => {
    if (finish()) onCancel(hasMoved);
  };
  window.addEventListener('pointermove', move);
  window.addEventListener('pointerup', drop);
  window.addEventListener('pointercancel', cancel);
  return cancel;
}

/** A place for one drag, so that two presses never move two things. */
export function createDragSlot(): DragSlot {
  let cancelRunning: (() => void) | null = null;
  return {
    start(ev, handlers) {
      cancelRunning?.();
      cancelRunning = startPointerDrag(ev, handlers);
    },
    stop: () => cancelRunning?.(),
  };
}
