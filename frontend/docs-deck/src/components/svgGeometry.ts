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

/** Where a line of code may be broken: behind a blank, an opening bracket, a comma or a dot. */
const BREAK_BEHIND = /[\s([{,.]/;

/**
 * Text in at most `maxLines` lines of at most `max` characters, broken where code can be read on.
 * The last line ends in an ellipsis when something is missing.
 */
export function wrapText(text: string, max: number, maxLines: number): string[] {
  const lines: string[] = [];
  let rest = text.trim();
  while (rest.length > max && lines.length < maxLines - 1) {
    let end = max;
    while (end > 1 && !BREAK_BEHIND.test(rest[end - 1]!)) end -= 1;
    if (end <= max / 2) end = max;
    lines.push(rest.slice(0, end).trimEnd());
    rest = rest.slice(end).trimStart();
  }
  return [...lines, truncate(rest, max)];
}
