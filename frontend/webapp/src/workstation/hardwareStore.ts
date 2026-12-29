// What the page knows about this computer.
import { reactive } from 'vue';
import { requestHardware, type HardwareReport } from './hardwareApi';

/** The report is null until the app has given one; an older app never does. */
export const hardwareStore = reactive({ report: null as HardwareReport | null });

/** Read the report again; the last one stays when the app does not answer. */
export async function refreshHardware(): Promise<boolean> {
  const report = await requestHardware();
  if (report) hardwareStore.report = report;
  return report !== null;
}
