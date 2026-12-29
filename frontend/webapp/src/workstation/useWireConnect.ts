// Connects two nodes by hand: drag a wire from an output to an input, or click one after the other.
import { computed, onBeforeUnmount, ref, type ComputedRef, type Ref } from 'vue';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { InputPin, NodeId, PinId } from '../types/pipeline';
import { isNodeLocked } from './appFacts';
import { ignoreClickAfterDrag } from './dragClickGuard';
import { useListener } from './listener';
import type { DragSlot } from './pointerDrag';
import { showToast } from './toast';
import { NODE_PINS, type WireDrawing } from './useWireDrawing';
import { computeAdaptiveWireBezier, normalizePin, tempWireTargetSide, type DockSide } from './wireGeometry';
import { connectNodes, removeEdge } from './wsGraph';
import { graphEdges } from './wsState';

/** A pin of a node. */
export interface PinPlace { node: NodeId; pin: PinId }
interface ConnectState { fromNode: NodeId; isAnc: boolean }
interface TempWire { x1: number; y1: number; x2: number; y2: number; fromSide: DockSide; isAnc: boolean }

export interface WireConnect {
  /** The dashed wire to the pointer. */
  tempWire: Ref<TempWire | null>;
  tempPath: ComputedRef<string>;
  /** The output a wire is being drawn from. */
  activePin: Ref<PinPlace | null>;
  /** The input the wire would connect to now. */
  hoverPin: Ref<PinPlace | null>;
  /** True between the two clicks of a connection. */
  isConnecting: ComputedRef<boolean>;
  onPinDown(nodeId: NodeId, pin: PinId, ev: PointerEvent): void;
  cancelClickConnect(): void;
}

/** What a press on a pin does. */
export function useWireConnect(svg: Ref<SVGSVGElement | null>, { docks, pinCenter }: WireDrawing, drag: DragSlot): WireConnect {
  const tempWire = ref<TempWire | null>(null);
  const activePin = ref<PinPlace | null>(null);
  const hoverPin = ref<PinPlace | null>(null);
  const clickConnect = ref<ConnectState | null>(null);
  const isConnecting = computed(() => clickConnect.value !== null);

  const tempPath = computed(() => {
    const dashed = tempWire.value;
    if (!dashed) return '';
    return computeAdaptiveWireBezier(dashed.x1, dashed.y1, dashed.fromSide, dashed.x2, dashed.y2, tempWireTargetSide(dashed.x2 - dashed.x1, dashed.y2 - dashed.y1));
  });

  /** The input pin of another node under the pointer. */
  function pinFromPoint(x: number, y: number, excludeNode: NodeId): { node: NodeId; pin: PinId } | null {
    const hovered = document.elementFromPoint(x, y);
    const pinEl = hovered?.closest<HTMLElement>('.ra-pin');
    if (!pinEl) return null;
    const pin = pinEl.dataset.pin as PinId;
    const node = pinEl.closest<HTMLElement>('.ra-audio-node')?.dataset.nodeId as NodeId | undefined;
    if (!node || pin === 'pin-out' || node === excludeNode) return null;
    return { node, pin };
  }

  /** Draw the dashed wire from an output to the pointer. */
  function updateTempWire(fromNode: NodeId, isAnc: boolean, clientX: number, clientY: number): void {
    const svgRect = svg.value?.getBoundingClientRect();
    if (!svgRect) return;
    const start = pinCenter(fromNode, 'pin-out', svgRect);
    if (!start) return;
    const side = docks.value[fromNode]?.['pin-out']?.side ?? 'right';
    tempWire.value = { x1: start.x, y1: start.y, x2: clientX - svgRect.left, y2: clientY - svgRect.top, fromSide: side, isAnc };
    hoverPin.value = pinFromPoint(clientX, clientY, fromNode);
  }

  /** The dashed wire follows the pointer between the two clicks. */
  function onClickConnectMove(ev: PointerEvent): void {
    if (clickConnect.value) updateTempWire(clickConnect.value.fromNode, clickConnect.value.isAnc, ev.clientX, ev.clientY);
  }

  /** End a connection that was started by a click. */
  function cancelClickConnect(): void {
    activePin.value = null;
    hoverPin.value = null;
    clickConnect.value = null;
    tempWire.value = null;
    window.removeEventListener('pointermove', onClickConnectMove);
  }

  /** Start a connection that the next click on a pin completes. */
  function enterClickConnect(fromNode: NodeId, isAnc: boolean): void {
    cancelClickConnect();
    clickConnect.value = { fromNode, isAnc };
    activePin.value = { node: fromNode, pin: 'pin-out' };
    window.addEventListener('pointermove', onClickConnectMove);
  }

  /** Drag a wire off an output; a press that does not move starts or ends a click connection. */
  function startWire(nodeId: NodeId, ev: PointerEvent): void {
    const isAnc = nodeId === 'anc_input';
    drag.start(ev, {
      /** The dashed wire follows the drag; a drag ends a connection that was started by a click. */
      onMove: (move, { hasMoved }) => {
        if (hasMoved && clickConnect.value) {
          cancelClickConnect();
          activePin.value = { node: nodeId, pin: 'pin-out' };
        }
        updateTempWire(nodeId, isAnc, move.clientX, move.clientY);
      },
      /** Connect on a pin; a press that did not move starts or ends a click connection. */
      onDrop: (up, hasMoved) => {
        hoverPin.value = null;
        if (hasMoved) {
          ignoreClickAfterDrag(); // let go over its own card, the wire would open it
          const target = pinFromPoint(up.clientX, up.clientY, nodeId);
          if (target) connectNodes(nodeId, 'pin-out', target.node, target.pin as InputPin);
          activePin.value = null;
          tempWire.value = null;
        } else if (clickConnect.value && clickConnect.value.fromNode === nodeId) {
          cancelClickConnect();
        } else {
          enterClickConnect(nodeId, isAnc);
        }
      },
      /** A cancelled drag leaves no dashed wire. */
      onCancel: () => {
        hoverPin.value = null;
        activePin.value = null;
        tempWire.value = null;
      },
    });
    activePin.value = { node: nodeId, pin: 'pin-out' };
  }

  /** The second click of a click connection: the pressed input takes the wire. */
  function finishClickConnect(nodeId: NodeId, pin: InputPin): void {
    const source = clickConnect.value?.fromNode;
    if (source && source !== nodeId) connectNodes(source, 'pin-out', nodeId, pin);
    cancelClickConnect();
  }

  /** Remove the wire that ends in this input. */
  function disconnectInput(nodeId: NodeId, pin: PinId): void {
    const existing = graphEdges.value.find((wire) => wire.toNode === nodeId && normalizePin(NODE_PINS[nodeId] || [], wire.toPin) === pin);
    if (existing) removeEdge(existing.id);
  }

  /** A press on a pin starts, completes or removes a wire. */
  function onPinDown(nodeId: NodeId, pin: PinId, ev: PointerEvent): void {
    if (ev.button !== 0) return;
    ev.stopPropagation();
    if (isNodeLocked(nodeId)) showToast(LOCKED_NODE_TEXT.wire, 'error');
    else if (pin === 'pin-out') startWire(nodeId, ev);
    else if (clickConnect.value) finishClickConnect(nodeId, pin);
    else disconnectInput(nodeId, pin);
  }

  /** A press beside the pins ends a click connection. */
  function onDocumentPointerDown(ev: PointerEvent): void {
    if (clickConnect.value && !(ev.target as HTMLElement).closest('.ra-pin')) cancelClickConnect();
  }

  /** Escape ends a click connection. */
  function onKey(ev: KeyboardEvent): void {
    if (ev.key === 'Escape') cancelClickConnect();
  }

  useListener(document, 'pointerdown', onDocumentPointerDown);
  useListener(document, 'keydown', onKey);
  onBeforeUnmount(cancelClickConnect);

  return { tempWire, tempPath, activePin, hoverPin, isConnecting, onPinDown, cancelClickConnect };
}
