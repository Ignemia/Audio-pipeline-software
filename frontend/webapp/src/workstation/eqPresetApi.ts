// The preset library of the backend: reading its replies and the four requests.
import { API_PATHS } from '../constants/apiPaths.ts';
import { PITCH_ORDER, PRESET_TEXT, type VoicePitch } from '../constants/eqPresetConstants.ts';
import { isEqCurveType } from '../constants/eqCurveTypes.ts';
import { MAX_BANDS, MIN_BANDS } from '../constants/eqLimits.ts';
import { list, record, text } from './apiValues.ts';
import type { EqPresetCurve, EqPresetLibrary } from './eqPresets.ts';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp.ts';

/** The answer of a preset request: the new library, or why not. */
export type LibraryReply =
  | { ok: true; library: EqPresetLibrary; savedId: string }
  | { ok: false; error: string };

/** A list of exactly `length` finite numbers, or null. */
function numbersOf(value: unknown, length: number): number[] | null {
  return Array.isArray(value) && value.length === length && value.every((item) => Number.isFinite(item))
    ? (value as number[])
    : null;
}

/** The gains per pitch of a built-in preset; null without any, or with a wrong one. */
function parseCurves(value: unknown, length: number): Partial<Record<VoicePitch, number[]>> | null {
  const curves: Partial<Record<VoicePitch, number[]>> = {};
  for (const pitch of PITCH_ORDER) {
    const raw = record(value)[pitch];
    if (raw === undefined) continue;
    const gains = numbersOf(raw, length);
    if (!gains) return null;
    curves[pitch] = gains;
  }
  return Object.keys(curves).length > 0 ? curves : null;
}

/** The complete curve of an own preset, or null. */
function parseCurve(value: unknown): EqPresetCurve | null {
  const raw = record(value);
  const count = Number(raw.bandCount);
  if (!Number.isInteger(count) || count < MIN_BANDS || count > MAX_BANDS) return null;
  const frequencies = numbersOf(raw.frequencies, count);
  const gains = numbersOf(raw.gains, count);
  const slopes = numbersOf(raw.slopes, count);
  const slopeManual = numbersOf(raw.slopeManual, count);
  const curveType = text(raw.curveType);
  if (!frequencies || !gains || !slopes || !slopeManual) return null;
  if (!isEqCurveType(curveType) || frequencies.some((hz) => hz <= 0)) return null;
  return { bandCount: count, frequencies, gains, slopes, slopeManual, curveType };
}

/** The `data` of a library reply; null when anything in it cannot be read. */
export function parseLibrary(data: unknown): EqPresetLibrary | null {
  const raw = record(data);
  const frequencies = Array.isArray(raw.frequencies) ? numbersOf(raw.frequencies, raw.frequencies.length) : null;
  if (!frequencies || frequencies.length < MIN_BANDS || frequencies.some((hz) => hz <= 0)) return null;
  if (!Array.isArray(raw.presets) || !Array.isArray(raw.own)) return null;
  const library: EqPresetLibrary = { frequencies, presets: [], own: [] };
  for (const one of list(raw.presets)) {
    const curves = parseCurves(one.curves, frequencies.length);
    const id = text(one.id);
    if (!id || !curves) return null;
    library.presets.push({ id, title: text(one.title, id), note: text(one.note), hidden: one.hidden === true, curves });
  }
  for (const one of list(raw.own)) {
    const curve = parseCurve(one.curve);
    const id = text(one.id);
    if (!id || !curve) return null;
    library.own.push({ id, title: text(one.title, id), hidden: one.hidden === true, curve });
  }
  return library;
}

/** Send one request; every one of them is answered with the whole library. */
async function requestLibrary(method: string, path: string, body?: unknown): Promise<LibraryReply> {
  try {
    const res = await apiCall(method, path, body);
    if (!res.ok || !isSuccess(res)) return { ok: false, error: messageOf(res, PRESET_TEXT.requestFailed) };
    const data = dataOf(res);
    const library = parseLibrary(data);
    if (!library) return { ok: false, error: PRESET_TEXT.badReply };
    return { ok: true, library, savedId: text(data?.saved_id) };
  } catch {
    return { ok: false, error: PRESET_TEXT.requestFailed };
  }
}

/** The address of one preset. */
const presetPath = (id: string): string => `${API_PATHS.eqPresets}/${encodeURIComponent(id)}`;

/** Read the library. */
export const fetchLibrary = (): Promise<LibraryReply> => requestLibrary('GET', API_PATHS.eqPresets);

/** Save a curve as a new own preset. */
export const createPreset = (title: string, curve: EqPresetCurve): Promise<LibraryReply> =>
  requestLibrary('POST', API_PATHS.eqPresets, { title, curve });

/** Rename, hide or show a preset. */
export const updatePreset = (id: string, change: { title?: string; hidden?: boolean }): Promise<LibraryReply> =>
  requestLibrary('PUT', presetPath(id), change);

/** Delete an own preset. */
export const removePreset = (id: string): Promise<LibraryReply> => requestLibrary('DELETE', presetPath(id));
