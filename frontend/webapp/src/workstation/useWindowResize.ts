// Dragging a handle of the window frame: the size follows the pointer and is saved on release.
import { onBeforeUnmount, ref, type Ref } from 'vue';
import { RESIZE_CURSORS } from '../constants/windowLayout';
import { saveWindowSize, showWindowSize } from './windowLayout';
import { windowSize } from './wsState';

/** The resizing of the window for the component that holds the handles. */
export interface WindowResize {
  isResizing: Ref<boolean>;
  startResize: (dir: string, ev: MouseEvent) => void;
}

/** A drag that still runs ends with the component. */
export function useWindowResize(): WindowResize {
  const isResizing = ref(false);
  let stopActiveResize: (() => void) | null = null;

  /** Follow the pointer until it is released; `dir` names the edges that move, such as "tl". */
  function startResize(dir: string, ev: MouseEvent): void {
    ev.preventDefault();
    ev.stopPropagation();
    stopActiveResize?.();
    const startX = ev.clientX;
    const startY = ev.clientY;
    const startW = windowSize.width;
    const startH = windowSize.height;
    isResizing.value = true;
    document.body.style.userSelect = 'none';
    document.body.style.cursor = RESIZE_CURSORS[dir] || 'default';
    /** Take the size the pointer asks for. */
    const onMove = (moveEvent: MouseEvent): void => {
      const dx = moveEvent.clientX - startX;
      const dy = moveEvent.clientY - startY;
      let width = startW;
      let height = startH;
      if (dir.includes('r')) width = startW + dx;
      if (dir.includes('l')) width = startW - dx;
      if (dir.includes('b')) height = startH + dy;
      if (dir.includes('t')) height = startH - dy;
      showWindowSize(width, height);
    };
    /** End the drag; a cancelled one is not saved. */
    const cleanup = (persist: boolean): void => {
      stopActiveResize = null;
      isResizing.value = false;
      document.body.style.userSelect = '';
      document.body.style.cursor = '';
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      window.removeEventListener('pointercancel', onCancel);
      if (persist) saveWindowSize();
    };
    /** The pointer was released: keep the new size. */
    const onUp = (): void => cleanup(true);
    /** The drag was broken off: do not save the size. */
    const onCancel = (): void => cleanup(false);
    stopActiveResize = onCancel;
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    window.addEventListener('pointercancel', onCancel);
  }

  onBeforeUnmount(() => stopActiveResize?.());
  return { isResizing, startResize };
}
