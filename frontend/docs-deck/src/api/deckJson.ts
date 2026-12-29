import { sharedHttpClient } from '@shared/api/HttpClient';
import { DECK_DATA_ROOT } from './deckDataPaths';

/** True for a JSON object: not a list, a text or null. */
export function isRecord(body: unknown): body is Record<string, unknown> {
  return typeof body === 'object' && body !== null && !Array.isArray(body);
}

/** Fetches a deck JSON file and rejects non-JSON bodies (e.g. an index.html SPA fallback). */
export async function getDeckJson<T>(path: string, isValid: (body: unknown) => boolean): Promise<T> {
  const body: unknown = await sharedHttpClient.get<unknown>(path);
  if (!isValid(body)) {
    const kind = typeof body === 'string' ? 'text/HTML instead of JSON' : 'JSON with an unexpected shape';
    throw new Error(`${path} returned ${kind}; the server must expose docs/deck_data at ${DECK_DATA_ROOT}`);
  }
  return body as T;
}
