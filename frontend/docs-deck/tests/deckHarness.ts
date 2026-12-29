// The deck's modules under node: the @shared alias, missing file endings and a server without axios.
// Import the modules under test with `await import` after this file.
import { registerHooks } from 'node:module';

const SHARED_SRC = new URL('../../shared/src/', import.meta.url).href;
const HTTP_CLIENT_STUB =
  'data:text/javascript,export const sharedHttpClient = { get: (url) => globalThis.deckServer(url) }; export class HttpClient {}';

registerHooks({
  /** Stands in for the HTTP client and adds the .ts that the bundler would add. */
  resolve(specifier, context, next) {
    if (/^(@shared|\.)\/api\/HttpClient$/.test(specifier)) return { url: HTTP_CLIENT_STUB, shortCircuit: true };
    const parent = context.parentURL ?? '';
    const isOurs = /\/(docs-deck|shared)\/src\//.test(parent) || specifier.startsWith('@shared/');
    const target = specifier.replace(/^@shared\//, SHARED_SRC);
    const isBare = isOurs && /^(\.|file:)/.test(target) && !/\.\w+$/.test(target);
    return next(isBare ? `${target}.ts` : target, context);
  },
});

/** Answers for the deck data addresses; a test replaces it. */
export function serve(answer: (url: string) => Promise<unknown>): boolean {
  Object.assign(globalThis, { deckServer: answer });
  return true;
}
