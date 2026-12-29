import type { MilestoneTask } from '../types/deck';
import { plainText } from './richTextTokens';
import { truncate } from './svgGeometry';

const MAX_OPEN_NAMES = 3;
const MAX_NAME_CHARS = 40;

export interface MilestoneProgress {
  done: number;
  total: number;
  /** "20 of 24 items ticked". */
  summary: string;
  /** What is still open, by the first words of the items; empty when everything is ticked. */
  open: string;
}

/** The ticked share of all items of a milestone; a task with one open tick still counts its rest. */
export function milestoneProgress(tasks: MilestoneTask[]): MilestoneProgress {
  const items = tasks.flatMap((task) => task.deliverables);
  const done = items.filter((item) => item.done).length;
  const names = items
    .filter((item) => !item.done)
    .map((item) => truncate(plainText(item.text).split(' (')[0] ?? '', MAX_NAME_CHARS));
  const distinct = [...new Set(names)];
  const more = distinct.length - MAX_OPEN_NAMES;
  const shown = distinct.slice(0, MAX_OPEN_NAMES).join(', ');
  return {
    done,
    total: items.length,
    summary: `${done} of ${items.length} items ticked`,
    open: more > 0 ? `${shown} and ${more} more` : shown,
  };
}
