// Minimal fetch wrapper matching the legacy bridge's request shapes (no-store GETs, JSON bodies).
export interface ApiResult {
  ok: boolean;
  status: number;
  json: Record<string, unknown> | null;
}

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

export function dataOf(result: ApiResult): Record<string, unknown> | null {
  const d = result.json ? result.json.data : null;
  return d && typeof d === 'object' ? (d as Record<string, unknown>) : null;
}

export function isSuccess(result: ApiResult): boolean {
  return Boolean(result.json && result.json.success);
}

export function messageOf(result: ApiResult, fallback: string): string {
  const m = result.json ? result.json.message : null;
  return typeof m === 'string' && m ? m : fallback;
}
