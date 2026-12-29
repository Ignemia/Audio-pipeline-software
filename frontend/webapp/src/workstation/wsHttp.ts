// Minimal fetch wrapper for the app's API: no-store GETs, JSON bodies.
import { NO_ANSWER_PREVIEW_TOAST } from '../constants/toastConstants.ts';

/** The answer to one request. */
export interface ApiResult {
  ok: boolean;
  status: number;
  json: Record<string, unknown> | null;
}

/** Send one request and read its JSON answer. */
export async function apiCall(method: string, path: string, body?: unknown): Promise<ApiResult> {
  const init: RequestInit = { method, cache: 'no-store' };
  if (body !== undefined) {
    init.headers = { 'Content-Type': 'application/json' };
    init.body = JSON.stringify(body);
  }
  const res = await fetch(path, init);
  let json: Record<string, unknown> | null = null;
  try {
    json = (await res.json()) as Record<string, unknown>;
  } catch {
    json = null;
  }
  return { ok: res.ok, status: res.status, json };
}

/** The data of an answer; null without one. */
export function dataOf(result: ApiResult): Record<string, unknown> | null {
  const d = result.json ? result.json.data : null;
  return d && typeof d === 'object' ? (d as Record<string, unknown>) : null;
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

/** Why an action failed, in words for the user: a request that nothing answers throws a TypeError. */
export function failureText(err: unknown): string {
  return err instanceof TypeError ? NO_ANSWER_PREVIEW_TOAST : errorText(err);
}

/** Stands in for the reason when the app gives none. */
export const REFUSED_TEXT = 'The app refused it.';

/** The reason the app gives, or the fallback. */
export function messageOf(result: ApiResult, fallback: string): string {
  const m = result.json ? result.json.message : null;
  return typeof m === 'string' && m ? m : fallback;
}
