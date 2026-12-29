// One packet of live values, read once at the border: a value of a wrong type counts as not measured.
import { numOrNull, record, recordOrNull } from './apiValues.ts';

/** The own values of one node, by the names in constants/telemetryKeys.ts and the UiConstants files. */
export type Metrics = Record<string, unknown>;

/** What the app reports about one node. */
export interface NodeReading {
  peak_dbfs?: number;
  rms_dbfs?: number;
  is_bypassed?: boolean;
  custom_metrics?: Metrics;
}

/** The live values of the app; one that is missing was not measured. */
export interface TelemetryPacket {
  timestamp_ns?: number;
  total_dsp_us?: number;
  input_peak_dbfs?: number;
  input_rms_dbfs?: number;
  output_peak_dbfs?: number;
  output_rms_dbfs?: number;
  node_metrics?: Partial<Record<string, NodeReading>>;
}

/** The value when it is a number, else nothing. */
const measured = (value: unknown): number | undefined => numOrNull(value) ?? undefined;

/** Read what the app reports about one node. */
function readNode(raw: unknown): NodeReading {
  const node = record(raw);
  return {
    peak_dbfs: measured(node.peak_dbfs),
    rms_dbfs: measured(node.rms_dbfs),
    is_bypassed: node.is_bypassed === true,
    custom_metrics: recordOrNull(node.custom_metrics) ?? undefined,
  };
}

/** Read one packet of the stream or of an answer. */
export function readTelemetryPacket(data: Record<string, unknown>): TelemetryPacket {
  const nodes = Object.entries(record(data.node_metrics)).map(([nodeId, raw]) => [nodeId, readNode(raw)]);
  return {
    timestamp_ns: measured(data.timestamp_ns),
    total_dsp_us: measured(data.total_dsp_us),
    input_peak_dbfs: measured(data.input_peak_dbfs),
    input_rms_dbfs: measured(data.input_rms_dbfs),
    output_peak_dbfs: measured(data.output_peak_dbfs),
    output_rms_dbfs: measured(data.output_rms_dbfs),
    node_metrics: Object.fromEntries(nodes),
  };
}
