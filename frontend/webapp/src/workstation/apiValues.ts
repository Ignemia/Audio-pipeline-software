// Safe reads of values that came from the server: a wrong type becomes a fallback, never an error.
/** The value if it is a finite number, else the fallback. */
export const num = (value: unknown, fallback = 0): number =>
  typeof value === 'number' && Number.isFinite(value) ? value : fallback;
/** The value when it is a number, else null. */
export const numOrNull = (value: unknown): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null;
/** The value if it is a text, else the fallback. */
export const text = (value: unknown, fallback = ''): string => (typeof value === 'string' ? value : fallback);
/** The value when it is an object, else an empty one. */
export const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' ? (value as Record<string, unknown>) : {};
/** The value when it is an object, else null. */
export const recordOrNull = (value: unknown): Record<string, unknown> | null =>
  value && typeof value === 'object' ? (value as Record<string, unknown>) : null;
/** The value when it is a list of finite numbers only, else null. */
export const numberList = (value: unknown): number[] | null =>
  Array.isArray(value) && value.every((item) => Number.isFinite(item)) ? (value as number[]) : null;
/** The value as a list of objects; empty when it is no list. */
export const list = (value: unknown): Record<string, unknown>[] => (Array.isArray(value) ? value.map(record) : []);
