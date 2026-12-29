// The one meaning of "dropouts", for every place that shows them.
import type { SinkStatus } from '../types/outputRouting.ts';
import { num } from './apiValues.ts';

/** How often sound was lost on the way into a device, for whatever reason. */
export function sinkDropouts(sink: SinkStatus): number {
  return [
    sink.underruns, sink.overruns, sink.hard_skips, sink.device_holes, sink.dropped_blocks, sink.failed_blocks,
    sink.failed_callbacks,
  ].reduce<number>((sum, count) => sum + num(count), 0);
}
