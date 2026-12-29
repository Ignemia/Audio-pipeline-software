// Moves a card of the graph with the pointer.
import { ref, type Ref } from 'vue';
import { CANVAS_MARGIN_PX, DRAG_CLICK_GUARD_MS } from '../constants/canvasConstants';
import type { NodeId } from '../types/pipeline';
import type { DragSlot } from './pointerDrag';
import { saveCardPlaces } from './settingsSave';
import { canvasScale } from './windowLayout';
import { nodePositions, ui } from './wsState';

export interface CardDrag {
  /** The card that is being moved. */
  draggingId: Ref<NodeId | null>;
  onPointerDown(ev: PointerEvent): void;
}

/** What a press on the cards does. */
export function useCardDrag(drag: DragSlot): CardDrag {
  const draggingId = ref<NodeId | null>(null);

  /** A press on a card, away from its controls, starts a drag. */
  function onPointerDown(ev: PointerEvent): void {
    if (ev.button !== 0) return;
    const target = ev.target as HTMLElement;
    if (target.closest('.ra-pin') || target.closest('button') || target.closest('input')) return;
    const node = target.closest<HTMLElement>('.ra-audio-node');
    if (!node) return;
    const nodeId = node.dataset.nodeId as NodeId;
    const initX = nodePositions[nodeId].x;
    const initY = nodePositions[nodeId].y;
    const scale = canvasScale.value;
    /** A card that was dragged is not opened by the click that ends the drag; a drop is saved. */
    const endCardDrag = (hasMoved: boolean, persist: boolean): void => {
      if (!hasMoved) return;
      draggingId.value = null;
      ui.justDraggedNode = true;
      window.setTimeout(() => {
        ui.justDraggedNode = false;
      }, DRAG_CLICK_GUARD_MS);
      if (persist) void saveCardPlaces();
    };
    drag.start(ev, {
      /** Move the card with the pointer. */
      onMove: (_move, { dx, dy, hasMoved }) => {
        if (!hasMoved) return;
        draggingId.value = nodeId;
        nodePositions[nodeId] = { x: Math.max(CANVAS_MARGIN_PX, initX + dx / scale.x), y: Math.max(CANVAS_MARGIN_PX, initY + dy / scale.y) };
      },
      /** A moved card stays and is saved. */
      onDrop: (_up, hasMoved) => endCardDrag(hasMoved, true),
      /** A cancelled drag is not saved. */
      onCancel: (hasMoved) => endCardDrag(hasMoved, false),
    });
  }

  return { draggingId, onPointerDown };
}
