// Server-side output routing (Task 21-002A): virtual-input destination, user flags, server monitor.
import { API_PATHS } from '../constants/apiPaths';
import { TOAST_BRIEF_MS, TOAST_LONG_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import type { MonitorTarget, OutputRoutingPayload, ServerAudioDevice, SinkStatus } from '../types/outputRouting';
import { UNREADABLE_TEXT, unreadText, type ReadOutcome } from './deviceOptions';
import { takeAudioDevices } from './audioDevices';
import { showToast } from './toast';
import { record, recordOrNull, text } from './apiValues';
import { takeVirtualInput } from './virtualInputWatch';
import { acceptedData, apiCall, failureText, fetchData, messageOf, REFUSED_TEXT } from './wsHttp';

export const outputRouting = reactive({
  masterDevice: '', // '' = None (default, D5)
  monitorTarget: 'browser' as MonitorTarget,
  monitorDevice: '',
  userFlags: [] as string[],
  virtualOutputs: [] as ServerAudioDevice[],
  serverOutputs: [] as ServerAudioDevice[],
  devicesRead: null as ReadOutcome,
  routingRead: null as ReadOutcome,
  master: null as SinkStatus | null,
  monitor: null as SinkStatus | null,
  addOpen: false,
});

let routingChanges = 0; // counts changes when sent and when answered, so that older reads are dropped

/** A device list of an answer; empty when it is none. */
function asDevices(raw: unknown): ServerAudioDevice[] {
  return Array.isArray(raw) ? (raw as ServerAudioDevice[]) : [];
}

/** Take the device lists of an answer over; a list the answer does not carry stays. */
function applyDevices(data: Record<string, unknown>): void {
  takeAudioDevices(data);
  if (Array.isArray(data.outputs)) outputRouting.serverOutputs = data.outputs as ServerAudioDevice[];
}

/** The state of a stream in an answer; null without one. */
function asSink(raw: unknown): SinkStatus | null {
  return recordOrNull(raw) as SinkStatus | null;
}

/** Whether the app could read the devices for this answer. */
function routingOutcome(data: Record<string, unknown>): ReadOutcome {
  return data.device_problem ? 'unreadable' : true;
}

/** Take the routing of an answer over; without a list of virtual inputs the last one stays. */
function applyRouting(data: Record<string, unknown>): boolean {
  outputRouting.masterDevice = text(data.master_output_device);
  outputRouting.monitorTarget = data.monitor_output_target === 'hardware' ? 'hardware' : 'browser';
  outputRouting.monitorDevice = text(data.monitor_device_name);
  outputRouting.userFlags = Array.isArray(data.user_virtual_outputs) ? (data.user_virtual_outputs as string[]) : [];
  outputRouting.routingRead = routingOutcome(data);
  if (outputRouting.routingRead === true) outputRouting.virtualOutputs = asDevices(data.virtual_outputs);
  const status = record(data.status);
  outputRouting.master = asSink(status.master);
  outputRouting.monitor = asSink(status.monitor);
  return true;
}

/** Read the output routing. */
export async function loadOutputRouting(): Promise<boolean> {
  const sentAt = routingChanges;
  const data = await fetchData(API_PATHS.outputRouting);
  outputRouting.routingRead = data ? routingOutcome(data) : false;
  if (!data) return false;
  return sentAt === routingChanges ? applyRouting(data) : true;
}

/** Read the devices of the app's computer. */
export async function loadServerDevices(): Promise<boolean> {
  try {
    const data = acceptedData(await apiCall('GET', API_PATHS.devices));
    if (data) applyDevices(data);
    outputRouting.devicesRead = data ? true : 'unreadable';
    return data !== null;
  } catch {
    outputRouting.devicesRead = false;
    return false;
  }
}

/** What the output dialog says while it lists no virtual input. */
export function noCableText(): string {
  if (outputRouting.routingRead === 'unreadable') return `${UNREADABLE_TEXT}. Press “↻ Refresh devices” to try again.`;
  return unreadText(outputRouting.routingRead)
    || 'No virtual cable found. Install one, for example VB-Cable, then press “↻ Refresh devices”.';
}

/** What the add dialog says when it has no playback device to offer. */
export function noPlaybackText(): string {
  if (outputRouting.devicesRead === 'unreadable') return `${UNREADABLE_TEXT}. Close this and press “↻ Refresh devices” to try again.`;
  if (outputRouting.devicesRead === false) return 'The devices could not be read. Check that the app is running, then open this again.';
  return unreadText(outputRouting.devicesRead) || 'Every playback device is already listed as a virtual input.';
}

/** Change the output routing. */
export async function putOutputRouting(patch: OutputRoutingPayload): Promise<boolean> {
  routingChanges += 1;
  try {
    const res = await apiCall('PUT', API_PATHS.outputRouting, patch);
    const data = acceptedData(res);
    if (!data) {
      showToast(`The output was not changed. ${messageOf(res, REFUSED_TEXT)}`, 'error', TOAST_LONG_MS);
      return false;
    }
    applyRouting(data);
    takeVirtualInput(outputRouting.masterDevice, outputRouting.master); // who changed it says how it went
    return true;
  } catch (err) {
    showToast(`The output was not changed. ${failureText(err)}`, 'error', TOAST_LONG_MS);
    return false;
  } finally {
    routingChanges += 1;
  }
}

/** Choose the virtual input the voice goes to, and say how it went. */
export async function setMasterDestination(name: string): Promise<boolean> {
  const ok = await putOutputRouting({ master_output_device: name });
  if (!ok) return false;
  const state = outputRouting.master ? outputRouting.master.state : 'none';
  if (!name) showToast('Master output no longer streams into a virtual input.');
  else if (state === 'streaming') showToast(`Streaming the master output into "${name}"`, 'success');
  else showToast(`Could not open "${name}": ${outputRouting.master?.message || state}`, 'error', TOAST_LONG_MS);
  return state === 'streaming' || !name;
}

/** Mark a device as a virtual input, and choose it if asked. */
export async function flagVirtualInput(name: string, select: boolean): Promise<boolean> {
  const flags = outputRouting.userFlags.includes(name) ? outputRouting.userFlags : [...outputRouting.userFlags, name];
  const ok = await putOutputRouting({ user_virtual_outputs: flags });
  if (!ok) return false;
  await loadServerDevices();
  return select ? setMasterDestination(name) : true;
}

/** Take that mark away again. */
export async function unflagVirtualInput(name: string): Promise<boolean> {
  const flags = outputRouting.userFlags.filter((flaggedName) => flaggedName !== name);
  const patch: OutputRoutingPayload = { user_virtual_outputs: flags };
  if (outputRouting.masterDevice === name) patch.master_output_device = '';
  const ok = await putOutputRouting(patch);
  if (ok) await loadServerDevices();
  return ok;
}

/** Choose where the monitor plays. */
export async function setMonitorRoute(target: MonitorTarget, deviceName: string): Promise<boolean> {
  const patch: OutputRoutingPayload = { monitor_output_target: target };
  if (target === 'hardware') patch.monitor_device_name = deviceName;
  return putOutputRouting(patch);
}

/** True when the app plays the monitor itself. */
export function isServerMonitor(): boolean {
  return outputRouting.monitorTarget === 'hardware';
}

/** The name of the device the app monitors on. */
export function monitorTargetLabel(): string {
  return outputRouting.monitor?.device || outputRouting.monitorDevice || 'the default output';
}

/** Read the routing and the devices. */
export async function refreshOutputRouting(): Promise<boolean> {
  const [routingLoaded, devicesLoaded] = await Promise.all([loadOutputRouting(), loadServerDevices()]);
  return routingLoaded && devicesLoaded;
}

/**
 * Rescan the audio devices on the server (KD-011). The server closes the microphone stream for the
 * rescan and reopens it by name, so audio is gone for a moment; the lists here are updated after.
 */
export async function refreshDevices(): Promise<boolean> {
  try {
    const res = await apiCall('POST', API_PATHS.devicesRefresh, {});
    const data = acceptedData(res);
    if (!data) {
      showToast(`The device list was not refreshed. ${messageOf(res, REFUSED_TEXT)}`, 'error', TOAST_LONG_MS);
      return false;
    }
    applyDevices(data);
    if (!(await refreshOutputRouting())) {
      showToast('The device list was refreshed only in part. Try it again.', 'error', TOAST_LONG_MS);
      return false;
    }
    showToast('Device list refreshed', 'success', TOAST_BRIEF_MS);
    return true;
  } catch (err) {
    showToast(`The device list was not refreshed. ${failureText(err)}`, 'error', TOAST_LONG_MS);
    return false;
  }
}
