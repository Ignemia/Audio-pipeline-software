// Which entry of a list the address means.

/** The entry with the asked name; the first one when none is asked for, nothing for an unknown name. */
export function askedOrFirst<Entry>(
  entries: readonly Entry[],
  nameOf: (entry: Entry) => string,
  asked: string | undefined
): Entry | undefined {
  return asked ? entries.find((entry) => nameOf(entry) === asked) : entries[0];
}
