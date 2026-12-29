/** Smaller windows get small cards and tight spacing. */
export const COMPACT_BELOW = { width: 960, height: 580 };
/** Below this window height a node dialog has the tight spacing of a small window, so that no page of it scrolls. */
export const TIGHT_DIALOG_BELOW = 740;
/** Below this window height the Stats tiles have the tight spacing of a small window, so that their rows fit. */
export const TIGHT_STATS_BELOW = 670;
/** Below this window height Compare splits Sound and Details into two tabs, so the snapshot card never scrolls inside. */
export const SPLIT_COMPARE_BELOW = 790;
/** Below this window width Compare has no room for its six numbers side by side. */
export const COMPARE_NARROW_BELOW = 1200;
export const COMPACT_CANVAS_SCALE = { x: 0.6, y: 0.56 };
/** The resize handles of the window frame; the bottom-right one carries a grip drawing and stands on its own. */
export const RESIZE_HANDLES: ReadonlyArray<{ dir: string; title: string }> = [
  { dir: 't', title: 'Top' },
  { dir: 'b', title: 'Bottom' },
  { dir: 'l', title: 'Left' },
  { dir: 'r', title: 'Right' },
  { dir: 'tl', title: 'Top-Left' },
  { dir: 'tr', title: 'Top-Right' },
  { dir: 'bl', title: 'Bottom-Left' },
];
/** The pointer shown while a handle is dragged, by its direction. */
export const RESIZE_CURSORS: Record<string, string> = {
  t: 'ns-resize', b: 'ns-resize', l: 'ew-resize', r: 'ew-resize',
  tl: 'nwse-resize', br: 'nwse-resize', tr: 'nesw-resize', bl: 'nesw-resize',
};
