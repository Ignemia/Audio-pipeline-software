// The help text of every setting: what it does and suggested values. One file per node in
// ./clarifications, joined here.
import { ANC_CLARIFICATIONS } from './clarifications/anc.ts';
import { SPEECH_GATE_CLARIFICATIONS } from './clarifications/speechGate.ts';
import { GATE_CLARIFICATIONS } from './clarifications/gate.ts';
import { AEC_CLARIFICATIONS } from './clarifications/aec.ts';
import { HPF_CLARIFICATIONS } from './clarifications/hpf.ts';
import { COMPRESSOR_CLARIFICATIONS } from './clarifications/compressor.ts';
import { LIMITER_CLARIFICATIONS } from './clarifications/limiter.ts';
import { EQ_CLARIFICATIONS } from './clarifications/eq.ts';
import { DENOISE_CLARIFICATIONS } from './clarifications/denoise.ts';
import { IO_CLARIFICATIONS } from './clarifications/io.ts';

export interface ParamClarification {
  title: string;
  desc: string;
  higher: string;
  lower: string;
  suggestions: string;
  // Names of the two rows when the setting is a choice, not a number.
  higherTag?: string;
  lowerTag?: string;
}

export const PARAM_CLARIFICATIONS = {
  ...ANC_CLARIFICATIONS,
  ...SPEECH_GATE_CLARIFICATIONS,
  ...GATE_CLARIFICATIONS,
  ...AEC_CLARIFICATIONS,
  ...HPF_CLARIFICATIONS,
  ...COMPRESSOR_CLARIFICATIONS,
  ...LIMITER_CLARIFICATIONS,
  ...EQ_CLARIFICATIONS,
  ...DENOISE_CLARIFICATIONS,
  ...IO_CLARIFICATIONS,
} satisfies Record<string, ParamClarification>;

/** The key of one setting's help. */
export type HelpKey = keyof typeof PARAM_CLARIFICATIONS;
