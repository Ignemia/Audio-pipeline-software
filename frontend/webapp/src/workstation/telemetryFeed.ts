// The live values of the app: by stream, or by asking where that does not work.
import { reactive } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import { LevelMeterUiConstants } from '../constants/levelMeterUiConstants.ts';
import { TELEMETRY_POLL_MS } from '../constants/pollingConstants';
import { setOffline } from './connection';
import { createPoller } from './polling';
import { readTelemetryPacket, type TelemetryPacket } from './telemetryPacket';
import { TelemetryStreamClient } from './telemetryStreamClient';
import { fetchData } from './wsHttp';

/** The newest live values, however old they are; what is shown comes from telemetryAge. Only this module changes them. */
export const liveValues = reactive({
  outputPeakDb: null as number | null,
  dspTimeUs: null as number | null, // what the filters need for one block
  latestTelemetry: null as TelemetryPacket | null,
  telemetryAtMs: 0, // performance.now() of the newest packet
});

const telemetryStream = new TelemetryStreamClient();
let isPolling = false;
let pendingPacket: TelemetryPacket | null = null;
let packetFrameId: number | null = null;

/**
 * Show one packet of live values. The app answers with its last packet again when no sound runs, so
 * only one with a new time stamp counts as measured now.
 */
function applyTelemetryPacket(packet: TelemetryPacket): boolean {
  const isRepeated = packet.timestamp_ns !== undefined && packet.timestamp_ns === liveValues.latestTelemetry?.timestamp_ns;
  liveValues.latestTelemetry = packet;
  if (!isRepeated) liveValues.telemetryAtMs = performance.now();
  setOffline(false);
  liveValues.outputPeakDb = packet.output_peak_dbfs ?? LevelMeterUiConstants.NO_LEVEL_DBFS;
  liveValues.dspTimeUs = packet.total_dsp_us ?? 0;
  return true;
}

/** Ask once for the live values. */
async function pollTelemetry(): Promise<boolean> {
  const data = await fetchData(API_PATHS.telemetrySnapshot);
  return data ? applyTelemetryPacket(readTelemetryPacket(data)) : false;
}

const telemetryPoller = createPoller(pollTelemetry, TELEMETRY_POLL_MS);

/** Ask for the live values regularly. */
function startTelemetryPolling(): boolean {
  if (isPolling) return true;
  isPolling = true;
  telemetryPoller.start();
  telemetryPoller.ask();
  return true;
}

/** Stop asking. */
function stopTelemetryPolling(): boolean {
  isPolling = false;
  telemetryPoller.stop();
  return true;
}

/**
 * Stream packets arrive at 30 Hz; render at most once per animation frame so Vue never queues stale
 * frames.
 */
function onStreamPacket(data: Record<string, unknown>): boolean {
  stopTelemetryPolling();
  pendingPacket = readTelemetryPacket(data);
  if (packetFrameId !== null) return true;
  packetFrameId = window.requestAnimationFrame(() => {
    packetFrameId = null;
    if (pendingPacket !== null) applyTelemetryPacket(pendingPacket);
    pendingPacket = null;
  });
  return true;
}

/** Receive live values by stream, or by asking where that does not work. */
export function startTelemetryTransport(): boolean {
  stopTelemetryPolling();
  if (!telemetryStream.start(onStreamPacket, () => void startTelemetryPolling())) return startTelemetryPolling();
  return true;
}

/** Stop listening and asking. */
export function stopTelemetryTransport(): boolean {
  telemetryStream.stop();
  stopTelemetryPolling();
  if (packetFrameId !== null) window.cancelAnimationFrame(packetFrameId);
  packetFrameId = null;
  pendingPacket = null;
  return true;
}
