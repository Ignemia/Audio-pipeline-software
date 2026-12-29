// Measuring the room for the noise gate.
import { reactive } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import {
  CALIBRATION_DONE,
  CALIBRATION_FAILURES,
  CALIBRATION_RUNNING,
  CALIBRATION_UNFINISHED,
  GateUiConstants,
} from '../constants/gateUiConstants.ts';
import { GATE_TELEMETRY } from '../constants/telemetryKeys';
import { APP_NOT_RUNNING_TOAST, TOAST_LONG_MS } from '../constants/toastConstants';
import { num, numOrNull, record } from './apiValues';
import { connection } from './connection';
import { numberText } from './minusSign';
import { dropChangedPreset } from './nodePresetGuard';
import { showToast } from './toast';
import { apiCall, dataOf, failureText, fetchData, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { nodeStates, popup } from './wsState';

/** Whether the room is measured now. Only this module changes it. */
export const calibration = reactive({ calibrating: false });

/** What the gate says once its calibration is over, or null if it does not end. */
async function waitForCalibration(durationMs: number): Promise<{ outcome: string; params: Record<string, unknown> } | null> {
  let waitMs = durationMs;
  for (let poll = 0; poll < GateUiConstants.CALIBRATION_POLLS; poll++) {
    await new Promise((resolve) => window.setTimeout(resolve, waitMs));
    const data = await fetchData(`${API_PATHS.nodes}/gate`); // one lost answer does not end the measurement
    const outcome = record(record(data?.telemetry).custom_metrics)[GATE_TELEMETRY.calibrationResult];
    if (typeof outcome === 'string' && outcome !== CALIBRATION_RUNNING) return { outcome, params: record(data?.params) };
    waitMs = GateUiConstants.CALIBRATION_POLL_MS;
  }
  return null;
}

/** What the measurement changed, with the old numbers to go back to. */
function changeText(before: Record<string, unknown>, now: Record<string, unknown>): string {
  /** The new value of a setting, with the old one in brackets. */
  const change = (key: string): string =>
    `${numberText(Number(now[key]), { unit: 'dB' })} (before ${numberText(Number(before[key]))})`;
  return `Room measured. The gate now opens at ${change('thresh')} and closes at ${change('closeThresh')}.`;
}

/** Measure the room and take the gate levels the app finds. */
export async function calibrateGateRoomFloor(): Promise<boolean> {
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'measure the room'), 'error');
    return false;
  }
  calibration.calibrating = true;
  try {
    const res = await apiCall('POST', `${API_PATHS.nodes}/gate/calibrate`, {});
    if (!isSuccess(res)) {
      showToast(`The room was not measured. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    const end = await waitForCalibration(num(dataOf(res)?.duration_ms, 0));
    const thresh = numOrNull(end?.params.thresh);
    if (end?.outcome !== CALIBRATION_DONE || thresh === null) {
      const reason = CALIBRATION_FAILURES[end?.outcome ?? ''] ?? CALIBRATION_UNFINISHED;
      showToast(`The room was not measured. ${reason}`, 'error', TOAST_LONG_MS);
      return false;
    }
    const gate = nodeStates.gate;
    const before = { thresh: gate.thresh, closeThresh: gate.closeThresh };
    gate.thresh = thresh;
    gate.closeThresh = num(end.params.closeThresh, Math.max(GateUiConstants.MIN_THRESH_DB, thresh - GateUiConstants.BASIC_HYSTERESIS_DB));
    dropChangedPreset('gate', gate);
    // The gate already uses the measured levels, so Cancel must not send the old ones either.
    if (popup.nodeType === 'gate') {
      const levels = { thresh: gate.thresh, closeThresh: gate.closeThresh };
      for (const state of [popup.tempState, popup.snapshot]) {
        if (!state) continue;
        Object.assign(state, levels);
        dropChangedPreset('gate', state);
      }
    }
    showToast(changeText(before, gate), 'plain', TOAST_LONG_MS);
    return true;
  } catch (err) {
    showToast(`The room was not measured. ${failureText(err)}`, 'error');
    return false;
  } finally {
    calibration.calibrating = false;
  }
}
