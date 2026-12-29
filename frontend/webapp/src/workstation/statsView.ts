// What the Stats page shows, made from the live telemetry. A value nobody measured is a dash.
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import { STATS_HELP } from '../constants/statsHelp.ts';
import { GATE_TELEMETRY, IO_TELEMETRY } from '../constants/telemetryKeys.ts';
import type { SinkStatus } from '../types/outputRouting.ts';
import type { NodeId } from '../types/pipeline.ts';
import { num, numOrNull } from './apiValues.ts';
import { isEchoIdle, lufsText, nodeCustomMetrics } from './liveTelemetry.ts';
import { numberText, withMinusSign } from './minusSign.ts';
import { sinkDropouts } from './sinkDropouts.ts';
import type { Metrics, NodeReading, TelemetryPacket } from './telemetryPacket.ts';

export const NO_VALUE = '—';
const DC_OFFSET_DIGITS = 6;

/** One line of a tile. */
export interface StatsRow {
  name: string;
  /** What the name means, for people who do not work with sound. */
  help: string;
  value: string;
}

/** One tile of the Stats page. */
export interface StatsTile {
  id: string;
  title: string;
  /** Name of the colour token. */
  colour: string;
  value: string;
  unit: string;
  label: string;
  /** What the label means. */
  help: string;
  rows: StatsRow[];
}

/** What the Stats page is made from. */
export interface StatsInput {
  telemetry: TelemetryPacket | null;
  /** The stream into the virtual input. */
  stream: SinkStatus | null;
  /** How often sound was lost before the filters got it; null when unknown. */
  microphoneLosses?: number | null;
  isRunning: (id: NodeId) => boolean;
  /** False while the app gives no live numbers. */
  isAnswering?: boolean;
}

/** A number with its unit, or a dash. */
function shown(value: unknown, unit = '', digits = 1, sign = ''): string {
  const parsed = numOrNull(value);
  if (parsed === null) return NO_VALUE;
  return withMinusSign(`${sign}${numberText(parsed, { digits, unit })}`);
}

/** The large value of a tile; the unit disappears together with the number. */
function large(value: unknown, unit: string, digits = 1, sign = ''): { value: string; unit: string } {
  const text = shown(value, '', digits, sign);
  return { value: text, unit: text === NO_VALUE ? '' : unit };
}

/** A loudness as text, or a dash. */
function loudness(value: unknown): string {
  return numOrNull(value) === null ? NO_VALUE : lufsText(value);
}

/** What the total delay means, and why it is not complete while no virtual input is streaming. */
export function delayHelp(isStreaming: boolean): string {
  const help = 'How much later your voice arrives than you speak: microphone, filters and virtual input together. '
    + OBS_DELAY_HINT;
  return isStreaming ? help : `${help} ${NO_STREAM_HINT}`;
}

export const OBS_DELAY_HINT = 'In OBS, enter this number as the delay of your camera and game.';
export const NO_STREAM_HINT = 'Choose a virtual input first, then the number is complete.';

/** What the howl guard does: unknown without a measurement, else at work or not needed. */
function howlText(metrics: Metrics): string {
  if (numOrNull(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS]) === null) return NO_VALUE;
  const notched = num(metrics[AecUiConstants.TELEM_HOWL_BINS]);
  return notched > 0 ? `Notching (${notched})` : 'Clear';
}

/** The tile of the echo canceller. */
function echoTile(metrics: Metrics): StatsTile {
  const measured = numOrNull(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS]) !== null;
  const isIdle = measured && isEchoIdle(metrics);
  return {
    id: 'aec', title: 'Echo cancellation', colour: '--category-echo', label: 'ERLE',
    help: STATS_HELP.ECHO_TILE,
    ...(isIdle ? { value: 'Idle', unit: '' } : large(metrics[AecUiConstants.TELEM_ERLE_DB], 'dB')),
    rows: [
      { name: 'Loopback level', help: STATS_HELP.LOOPBACK_LEVEL, value: shown(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS], 'dBFS') },
      { name: 'Howl guard', help: STATS_HELP.HOWL_GUARD, value: howlText(metrics) },
      { name: 'Room dereverb', help: STATS_HELP.ROOM_DEREVERB, value: shown(metrics[AecUiConstants.TELEM_DEREVERB_DB], 'dB', 1, '-') },
    ],
  };
}

/** Why the big number of a tile is missing, in a few words; empty when nothing is known. */
function gapReason(tile: StatsTile, { stream, isRunning, isAnswering }: StatsInput): string {
  if (isAnswering === false) return 'App not answering';
  if (tile.id === 'stream') {
    if (stream?.state === 'streaming') return '';
    return stream?.device ? 'Virtual input not working' : 'No virtual input chosen';
  }
  if (!isRunning(tile.id as NodeId)) return 'Not in use';
  return tile.value === 'Idle' ? 'No sound from your speakers' : '';
}

/** A tile without a number shows the reason where the name of the number was. */
function explainGaps(tiles: StatsTile[], input: StatsInput): StatsTile[] {
  return tiles.map((tile) => {
    const isEmpty = tile.value === NO_VALUE || tile.value === 'Idle';
    const reason = isEmpty ? gapReason(tile, input) : '';
    return reason ? { ...tile, label: reason } : tile;
  });
}

/** All tiles of the Stats page for the newest packet. */
export function buildStatsTiles({ telemetry, stream, microphoneLosses, isRunning, isAnswering = true }: StatsInput): StatsTile[] {
  /** What the app reports about a running node; nothing for one that is not running. */
  const node = (id: NodeId): NodeReading => (isRunning(id) ? telemetry?.node_metrics?.[id] ?? {} : {});
  /** The own values of a running node. */
  const custom = (id: NodeId): Metrics => (isRunning(id) ? nodeCustomMetrics(telemetry, id) ?? {} : {});
  const input = node('input');
  const output = node('output');
  const comp = custom('comp');
  const limiter = custom('limiter');
  const sink = stream?.state === 'streaming' ? stream : null;
  return explainGaps([
    {
      id: 'input', title: 'Mic input', colour: '--category-io', label: 'Peak',
      help: STATS_HELP.INPUT_TILE,
      ...large(input.peak_dbfs, 'dBFS'),
      rows: [
        { name: 'RMS', help: STATS_HELP.RMS, value: shown(input.rms_dbfs, 'dBFS') },
        { name: 'DC offset', help: STATS_HELP.DC_OFFSET, value: shown(custom('input')[IO_TELEMETRY.dcOffset], '', DC_OFFSET_DIGITS) },
        { name: 'Room floor', help: STATS_HELP.ROOM_FLOOR, value: shown(custom('gate')[GATE_TELEMETRY.ambientFloorDbfs], 'dBFS') },
      ],
    },
    {
      id: 'output', title: 'Virtual output', colour: '--category-ai', label: 'Headroom',
      help: STATS_HELP.OUTPUT_TILE,
      ...large(custom('output')[IO_TELEMETRY.headroomDb], 'dB'),
      rows: [
        { name: 'Peak', help: STATS_HELP.OUTPUT_PEAK, value: shown(output.peak_dbfs, 'dBFS') },
        { name: 'RMS', help: STATS_HELP.RMS, value: shown(output.rms_dbfs, 'dBFS') },
      ],
    },
    {
      id: 'stream', title: 'Stream', colour: '--tile-yellow', label: 'Dropouts',
      help: STATS_HELP.STREAM_TILE,
      ...large(sink && sinkDropouts(sink), '', 0),
      rows: [
        { name: 'Buffer', help: STATS_HELP.BUFFER, value: shown(sink?.fill_ms, 'ms') },
        { name: 'Drift', help: STATS_HELP.DRIFT, value: shown(sink?.drift_ppm, 'ppm', 0) },
        { name: 'Lost at microphone', help: STATS_HELP.MICROPHONE_LOSSES, value: shown(microphoneLosses, '', 0) },
      ],
    },
    echoTile(custom('aec')),
    {
      id: 'comp', title: 'Compressor', colour: '--category-dynamics', label: 'Whisper lift',
      help: STATS_HELP.COMPRESSOR_TILE,
      ...large(comp[CompressorUiConstants.TELEM_WHISPER_BOOST_DB], 'dB', 1, '+'),
      rows: [
        { name: 'Scream tamed', help: STATS_HELP.SCREAM_TAMED, value: shown(comp[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB') },
        { name: 'Momentary loudness', help: STATS_HELP.MOMENTARY_LOUDNESS, value: loudness(comp[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) },
      ],
    },
    {
      id: 'limiter', title: 'Limiter', colour: '--tile-pink', label: 'Gain reduction',
      help: STATS_HELP.LIMITER_TILE,
      ...large(limiter[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB'),
      rows: [
        { name: 'Input true peak', help: STATS_HELP.INPUT_TRUE_PEAK, value: shown(limiter[LimiterUiConstants.TELEM_INPUT_TRUE_PEAK_DBTP], 'dBTP') },
        { name: 'Output true peak', help: STATS_HELP.OUTPUT_TRUE_PEAK, value: shown(limiter[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP], 'dBTP') },
      ],
    },
  ], { telemetry, stream, isRunning, isAnswering });
}
