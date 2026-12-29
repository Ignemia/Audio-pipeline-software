import { sortBy } from 'lodash-es';
import type { DecodedClass, ModuleEntry } from '../types/deck';

export interface ClassGroup {
  layer: string;
  classes: DecodedClass[];
}

/** True when the name, the module, the description or a function name holds the searched text. */
export function matchesClass(cls: DecodedClass, searched: string): boolean {
  const query = searched.trim().toLowerCase();
  if (!query) return true;
  const texts = [cls.name, cls.module, cls.doc, ...cls.methods.map((method) => method.name)];
  return texts.some((text) => text.toLowerCase().includes(query));
}

/** The classes by the area of the app, areas in the order of the module map, names in order. */
export function groupByLayer(classes: DecodedClass[], modules: ModuleEntry[]): ClassGroup[] {
  const byModule = new Map(modules.map((entry) => [entry.module, entry]));
  const groups = new Map<string, { column: number; classes: DecodedClass[] }>();
  for (const cls of classes) {
    const entry = byModule.get(cls.module);
    const layer = entry?.layer ?? 'Other';
    const group = groups.get(layer) ?? { column: entry?.column ?? modules.length, classes: [] };
    group.classes.push(cls);
    groups.set(layer, group);
  }
  return sortBy([...groups], [([, group]) => group.column, ([layer]) => layer]).map(([layer, group]) => ({
    layer,
    classes: sortBy(group.classes, 'name'),
  }));
}
