// A slider whose value is applied on release, while its number already follows the drag.
import { computed, reactive, ref } from 'vue';

export interface ReleaseSlider {
  /** Where the thumb stands. */
  readonly place: number;
  /** The number to show: the saved one, or the dragged one. */
  readonly value: number;
  drag(place: number): void;
  /** Ends the drag and returns the value to apply. */
  release(place: number): number;
}

/** `saved` reads the applied value; `toPlace` and `fromPlace` convert it to the slider and back. */
export function releaseSlider(
  saved: () => number,
  toPlace: (value: number) => number,
  fromPlace: (place: number) => number,
): ReleaseSlider {
  // The drag counts only while the saved value is the one it started from.
  const dragged = ref<{ place: number; from: number } | null>(null);
  const moved = computed(() => {
    const drag = dragged.value;
    return drag && drag.from === saved() && drag.place !== toPlace(drag.from) ? drag.place : null;
  });
  return reactive({
    place: computed(() => moved.value ?? toPlace(saved())),
    value: computed(() => (moved.value === null ? saved() : fromPlace(moved.value))),
    drag: (place: number): void => {
      dragged.value = { place, from: saved() };
    },
    release: (place: number): number => {
      dragged.value = null;
      return fromPlace(place);
    },
  });
}
