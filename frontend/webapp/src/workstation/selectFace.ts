// What a closed dropdown shows. The browser draws the chosen option in a box no style can reach, so it cuts
// long text in the middle of a letter. A button of our own inside the select can end it with an ellipsis.
// The same directive notes whether the open list went upwards, so that the box is joined on that side,
// and whether the list is wider than the box, and then on which side it sticks out.
import type { Directive } from 'vue';

const FACE_CLASS = 'ra-select__face';
const OPENS_UP_CLASS = 'is-open-up';
const WIDER_CLASS = 'is-list-wider';
const LEFT_CLASS = 'is-list-left';
// offsetWidth is a whole number, so a list not quite a pixel wider than it is only rounding.
const ROUNDING_PX = 1;

/** Show the text of the chosen option on the face. */
function showChoice(select: HTMLSelectElement): boolean {
  const face = select.querySelector(`:scope > .${FACE_CLASS}`);
  if (!face) return false;
  const text = select.selectedOptions[0]?.textContent?.trim() ?? '';
  if (face.textContent !== text) face.textContent = text;
  return true;
}

/**
 * After the list has opened, note on which side of the box it is and whether it is wider; false when the list
 * is open already, because it stays where it opened and its rows may have been scrolled away since.
 */
export function noteListShape(select: HTMLSelectElement): boolean {
  if (select.matches(':open')) return false;
  requestAnimationFrame(() => requestAnimationFrame(() => {
    // The list opens with the focused or chosen row in view; the first row may be scrolled out of it.
    const row = Array.from(select.options).find((option) => option === document.activeElement)
      ?? select.selectedOptions[0] ?? select.options[0];
    if (!row || !select.matches(':open')) return;
    const box = select.getBoundingClientRect();
    const place = row.getBoundingClientRect();
    // The list itself is measured: the rows of a scrolling list are narrower by its scrollbar.
    const listWidth = parseFloat(getComputedStyle(select, '::picker(select)').width);
    select.classList.toggle(OPENS_UP_CLASS, place.top < box.top);
    select.classList.toggle(WIDER_CLASS, listWidth - select.offsetWidth >= ROUNDING_PX);
    select.classList.toggle(LEFT_CLASS, place.left < box.left);
  }));
  return true;
}

/** `v-select-face` on a `<select>`. Browsers that draw their own list keep their own face too. */
export const selectFace: Directive<HTMLSelectElement> = {
  /** Give the list a face that shows its choice. */
  mounted(select) {
    if (!CSS.supports('appearance', 'base-select')) return;
    const face = document.createElement('button');
    face.type = 'button';
    face.className = FACE_CLASS;
    select.prepend(face);
    select.addEventListener('change', () => showChoice(select));
    select.addEventListener('pointerdown', () => noteListShape(select));
    select.addEventListener('keydown', () => noteListShape(select));
    showChoice(select);
  },
  /** Show the choice again after the list changed. */
  updated(select) {
    showChoice(select);
  },
};
