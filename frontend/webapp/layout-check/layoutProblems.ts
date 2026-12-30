// Runs inside the page: the function is sent there as text, so it may use nothing from outside itself.

/** What does not fit in the part of the page that `root` names, one line each; `mayScroll` is a list made to scroll. */
export function layoutProblems(root: string, mayScroll: string): string[] {
  /** Boxes may share an edge or a rounded pixel. */
  const SLACK_PX = 1;
  /** Words of different settings on one line, and a slider and a word, keep at least this part of the word's size apart. */
  const LEAST_GAP = 0.5;
  /** Letters reach this part of their size above and below the middle of their line. */
  const HALF_LETTER = 0.36;
  /** Texts that the browser places itself, and texts for a screen reader, which are cut to one pixel on purpose. */
  const NOT_LAID_OUT = 'select, svg, .ra-spoken-only';
  interface Box { left: number; top: number; right: number; bottom: number }
  interface Part { element: Element; name: string; box: Box; size: number; isText: boolean }

  const area = document.querySelector(root);
  if (!area) return [`${root} is not on the page`];
  const problems = new Set<string>();
  /** The words of an element, shortened, and its id: how a problem names it. */
  const nameOf = (element: Element): string => {
    const words = element.getAttribute('aria-label') ?? element.textContent?.trim() ?? '';
    return `"${words.replace(/\s+/g, ' ').slice(0, 40)}"${element.id ? ` #${element.id}` : ''}`;
  };
  /** True when the element is drawn, so neither hidden nor fully transparent. */
  const isSeen = (element: Element): boolean => element.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  /** How far two boxes overlap along one axis; negative is the gap between them. */
  const shared = (first: Box, second: Box, low: 'left' | 'top', high: 'right' | 'bottom'): number =>
    Math.min(first[high], second[high]) - Math.max(first[low], second[low]);

  /** What lies over a part of a list can be scrolled away from it. */
  const listAround = (element: Element): Element | null => element.closest(mayScroll);
  /** True when the inner box lies in the outer one, give or take a rounded pixel. */
  const isInside = (inner: Box, outer: Box): boolean =>
    shared(inner, outer, 'left', 'right') >= inner.right - inner.left - SLACK_PX
    && shared(inner, outer, 'top', 'bottom') >= inner.bottom - inner.top - SLACK_PX;
  /** A name the user gave may end in "…" when the pointer shows all of it. */
  const isShortened = (element: Element): boolean => getComputedStyle(element).textOverflow === 'ellipsis' && element.hasAttribute('title');

  /** True for words and sliders, which need room around them. */
  const keepsGap = ({ element, isText }: Part): boolean => isText || element.matches('input[type=range]');

  /** The nearest element around the text that is not part of a line. */
  const blockOf = (element: Element): Element => {
    let block = element;
    while (block.parentElement && getComputedStyle(block).display === 'inline') block = block.parentElement;
    return block;
  };

  /** Every piece of text, one part per line, and every control. */
  const parts: Part[] = [];
  const walker = document.createTreeWalker(area, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.nodeValue ?? '';
    const element = node.parentElement;
    if (!element || !/[\p{L}\p{N}?]/u.test(text) || !isSeen(element) || element.closest(NOT_LAID_OUT)) continue;
    const size = parseFloat(getComputedStyle(element).fontSize);
    const range = document.createRange();
    range.setStart(node, text.length - text.trimStart().length);
    range.setEnd(node, text.trimEnd().length);
    for (const line of range.getClientRects()) {
      const middle = (line.top + line.bottom) / 2;
      const right = isShortened(element) ? Math.min(line.right, element.getBoundingClientRect().right) : line.right;
      const box = { left: line.left, right, top: middle - HALF_LETTER * size, bottom: middle + HALF_LETTER * size };
      if (line.width > SLACK_PX) parts.push({ element, name: nameOf(element), box, size, isText: true });
    }
  }
  for (const element of area.querySelectorAll('button, input, select, textarea, [role="button"]')) {
    const box = element.getBoundingClientRect();
    if (isSeen(element) && box.width > SLACK_PX) parts.push({ element, name: nameOf(element), box, size: Infinity, isText: false });
  }

  for (const element of [area, ...area.querySelectorAll('*')]) {
    if (!isSeen(element) || element.matches(mayScroll)) continue;
    const { overflowX, overflowY } = getComputedStyle(element);
    const wide = element.scrollWidth - element.clientWidth;
    const high = element.scrollHeight - element.clientHeight;
    if (/auto|scroll/.test(overflowY) && high > SLACK_PX) problems.add(`scrolls by ${high} px: .${element.className}`);
    if (/auto|scroll/.test(overflowX) && wide > SLACK_PX) problems.add(`scrolls sideways by ${wide} px: .${element.className}`);
  }

  parts.push({ element: area, name: root, box: area.getBoundingClientRect(), size: Infinity, isText: false });
  for (const { element, name, box, isText } of parts) {
    for (let around = isText ? element : element.parentElement; around && around !== document.body; around = around.parentElement) {
      const { overflowX, overflowY } = getComputedStyle(around);
      if (/auto|scroll/.test(overflowX + overflowY)) break; // what a list hides is reported as scrolling
      const edge = around.getBoundingClientRect();
      const over = Math.max(
        overflowX === 'visible' ? 0 : Math.max(edge.left - box.left, box.right - edge.right),
        overflowY === 'visible' ? 0 : Math.max(edge.top - box.top, box.bottom - edge.bottom),
      );
      if (over > SLACK_PX) problems.add(`cut off by ${over.toFixed(1)} px: ${name}`);
    }
  }

  for (const [i, first] of parts.entries()) {
    for (const second of parts.slice(i + 1)) {
      if (first.element === second.element) continue; // the lines of one text
      if ((!first.isText && first.element.contains(second.element)) || (!second.isText && second.element.contains(first.element))) continue;
      if (listAround(first.element) !== listAround(second.element)) continue;
      // A small button may stand on a large one.
      if ((!first.isText && isInside(second.box, first.box)) || (!second.isText && isInside(first.box, second.box))) continue;
      const across = shared(first.box, second.box, 'left', 'right');
      const down = shared(first.box, second.box, 'top', 'bottom');
      if (down <= SLACK_PX) continue;
      if (across > SLACK_PX) {
        problems.add(`on each other by ${across.toFixed(1)} px: ${first.name} and ${second.name}`);
      } else if ((first.isText || second.isText) && keepsGap(first) && keepsGap(second) && blockOf(first.element) !== blockOf(second.element)
        && -across < LEAST_GAP * Math.min(first.size, second.size)) {
        problems.add(`only ${(-across).toFixed(1)} px apart: ${first.name} and ${second.name}`);
      }
    }
  }
  return [...problems];
}
