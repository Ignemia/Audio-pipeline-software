// Requests that must reach the app in the order the user made them.

/** Sends a request once the ones before it are answered; at once when none is open. */
export type RequestLine = <T>(send: () => Promise<T>) => Promise<T>;

/** A new line; a request that fails does not hold up the next one. */
export function createRequestLine(): RequestLine {
  let last: Promise<unknown> | null = null;
  return async (send) => {
    const answer = last ? last.then(send, send) : send();
    last = answer;
    try {
      return await answer;
    } finally {
      if (last === answer) last = null;
    }
  };
}

/** For everything the app saves that is no value of a single node: wires, global settings, the layout, whole documents. */
export const settingsLine = createRequestLine();
