// Minimal fetch wrapper for the app's API: no-store GETs, JSON bodies.
import { CHANGE_TIMEOUT_MS, READ_TIMEOUT_MS } from '../constants/pollingConstants.ts';
import { NO_ANSWER_PREVIEW_TOAST } from '../constants/toastConstants.ts';
import { recordOrNull } from './apiValues.ts';

/** The answer to one request. */
export interface ApiResult {
  ok: boolean;
  status: number;
  json: Record<string, unknown> | null;
}

let openWrites = 0; // requests that may change something and are not answered yet
let writeCount = 0; // counts them when sent and when answered

/** A mark for a question about the state that is sent now; hasWrittenSince wants it with the answer. */
export function writeMark(): number {
  return writeCount;
}

/** Whether the page changes something now or did after the mark, so that an answer may be older than that. */
export function hasWrittenSince(mark: number): boolean {
  return openWrites > 0 || writeCount !== mark;
}

/** Send one request and read its JSON answer. Throws when nothing answers, or not in time. */
export async function apiCall(method: string, path: string, body?: unknown): Promise<ApiResult> {
  if (method === 'GET') return request(method, path, body);
  writeCount += 1;
  openWrites += 1;
  try {
    return await request(method, path, body);
  } finally {
    writeCount += 1;
    openWrites -= 1;
  }
}

/** One request with its time limit. */
async function request(method: string, path: string, body?: unknown): Promise<ApiResult> {
  const signal = AbortSignal.timeout(method === 'GET' ? READ_TIMEOUT_MS : CHANGE_TIMEOUT_MS);
  const init: RequestInit = { method, cache: 'no-store', signal };
  if (body !== undefined) {
    init.headers = { 'Content-Type': 'application/json' };
    init.body = JSON.stringify(body);
  }
  const res = await fetch(path, init);
  let json: Record<string, unknown> | null = null;
  try {
    json = (await res.json()) as Record<string, unknown>;
  } catch {
    if (signal.aborted) throw signal.reason; // the rest of the answer never came
    json = null;
  }
  return { ok: res.ok, status: res.status, json };
}

/** The data of an answer; null without one. */
export function dataOf(result: ApiResult): Record<string, unknown> | null {
  return recordOrNull(result.json?.data);
}

/** True when the app did what the request asked for: the one rule for every answer. */
export function isSuccess(result: ApiResult): boolean {
  return result.ok && Boolean(result.json?.success);
}

/** The data of an answer that says yes; null for a refusal and for a yes without data. */
export function acceptedData(result: ApiResult): Record<string, unknown> | null {
  return isSuccess(result) ? dataOf(result) : null;
}

/** The data of one read; null when the app refuses, sends none or does not answer. */
export async function fetchData(path: string): Promise<Record<string, unknown> | null> {
  try {
    return acceptedData(await apiCall('GET', path));
  } catch {
    return null;
  }
}

/** The words of something that was thrown. */
export function errorText(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

/** Why an action failed, in words for the user: a request that nothing answers throws a TypeError or runs out of time. */
export function failureText(err: unknown): string {
  const isUnanswered = err instanceof TypeError || (err instanceof Error && err.name === 'TimeoutError');
  return isUnanswered ? NO_ANSWER_PREVIEW_TOAST : errorText(err);
}

/** Stands in for the reason when the app gives none. */
export const REFUSED_TEXT = 'The app refused it.';

/** The reason the app gives, or the fallback. */
export function messageOf(result: ApiResult, fallback: string): string {
  const message = result.json ? result.json.message : null;
  return typeof message === 'string' && message ? message : fallback;
}
