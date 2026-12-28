/** Shapes and text helpers shared by the SVG drawings of the deck. */
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Text cut to at most `max` characters; an ellipsis shows that something is missing. */
export function truncate(text: string, max: number): string {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}
