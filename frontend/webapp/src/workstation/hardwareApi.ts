// What the app found out about this computer: GET /api/hardware, read once at the border.
import { API_PATHS } from '../constants/apiPaths';
import { list, num, numOrNull, record, text } from './apiValues';
import { fetchData } from './wsHttp';

/** How much a computer can do; mirrors HardwareTier of the app. */
export const HARDWARE_TIERS = ['budget', 'mid', 'high'] as const;
export type HardwareTier = (typeof HARDWARE_TIERS)[number];
/** Mirrors ReportState of the app. */
export type HardwareState = 'checking' | 'ready' | 'failed';
/** Where a number comes from; mirrors FigureBasis of the app. */
export type FigureBasis = 'measured' | 'guessed' | 'none';

/** Mirrors HardwareWarningId of the app. */
export type HardwareWarningId = 'model_failed' | 'model_too_slow' | 'model_tight' | 'low_ram';

/** One hint of the app; the page has the words for its id. */
export interface HardwareWarning {
  id: HardwareWarningId;
  model: string;
  /** Key of the device, as in the status of AI Denoise. */
  device: string;
  basis: FigureBasis;
  /** Time per piece of sound; null when it is not known. */
  p95Ms: number | null;
  /** The time a model may take for it; null when the warning is not about a model. */
  limitMs: number | null;
  memoryGb: number | null;
}

/** One graphics card. */
export interface GraphicsCard {
  key: string;
  name: string;
  /** 0 when it is not known. */
  memoryMb: number;
}

/** The parts and the class of this computer; an empty name and 0 stand for "not known". */
export interface HardwareReport {
  state: HardwareState;
  tier: HardwareTier | null;
  processorName: string;
  cores: number;
  graphics: GraphicsCard[];
  /** False when the app could not look for graphics cards: an empty list says nothing then. */
  graphicsKnown: boolean;
  memoryMb: number;
  warnings: HardwareWarning[];
}

/** Read one hint. */
function readWarning(raw: Record<string, unknown>): HardwareWarning {
  const numbers = record(raw.numbers);
  return {
    id: text(raw.id) as HardwareWarningId,
    model: text(raw.model),
    device: text(raw.device),
    basis: text(raw.basis, 'none') as FigureBasis,
    p95Ms: numOrNull(numbers.p95_ms),
    limitMs: numOrNull(numbers.limit_ms),
    memoryGb: numOrNull(numbers.memory_gb),
  };
}

/** Read the answer of the app. */
export function readHardwareReport(data: Record<string, unknown>): HardwareReport {
  const processor = record(data.processor);
  return {
    state: text(data.state, 'failed') as HardwareState,
    tier: HARDWARE_TIERS.find((tier) => tier === data.tier) ?? null,
    processorName: text(processor.name),
    cores: num(processor.cores),
    graphics: list(data.graphics).map((card) => ({ key: text(card.key), name: text(card.name), memoryMb: num(card.memory_mb) })),
    graphicsKnown: data.graphics !== null,
    memoryMb: num(data.memory_mb),
    warnings: list(data.warnings).map(readWarning),
  };
}

/** Ask what the app knows about this computer; null when it does not say. */
export async function requestHardware(): Promise<HardwareReport | null> {
  const data = await fetchData(API_PATHS.hardware);
  return data ? readHardwareReport(data) : null;
}
