// The help texts of the settings of AI Denoise.
import type { ParamClarification } from '../clarifications.ts';
import { DENOISE_FAIL_LABEL, MUTE_LABEL, PASS_THROUGH_LABEL } from '../settingLabels.ts';

export const DENOISE_CLARIFICATIONS = {
  denoise_model: {
    title: 'Noise removal model',
    desc: 'The AI model that separates your voice from the noise. The list shows the models that suit the device above. Automatic tests the speed when the app starts and keeps the best one that is fast enough. Another model restarts the app.',
    higherTag: 'Cleaner',
    higher: 'Inworld, DPDFNet-8 and FastEnhancer-M: cleaner voice, more work.',
    lowerTag: 'Lighter',
    lower: 'DPDFNet-2 and FastEnhancer-S: less work.',
    suggestions: 'Leave it on Automatic.'
  },
  denoise_limit: {
    title: 'Strength',
    desc: 'How much the background may be turned down, in decibels. The rest of your microphone signal is mixed back in.',
    higher: 'Quieter background; at full strength only the cleaned voice is heard.',
    lower: 'Some room sound stays; the voice sounds more natural.',
    suggestions: 'Normal room: Balanced (28 dB). Noisy room: Strong (42 dB) or Maximum.'
  },
  denoise_fail: {
    title: DENOISE_FAIL_LABEL,
    desc: 'What plays for the moments when the model is too late.',
    higherTag: MUTE_LABEL,
    higher: 'Nothing is heard until noise removal recovers.',
    lowerTag: PASS_THROUGH_LABEL,
    lower: 'You stay audible: a short gap is as quiet as the sound before it, a longer one has the noise.',
    suggestions: `${PASS_THROUGH_LABEL} (default).`
  },
  denoise_stability: {
    title: 'Extra stability buffer',
    desc: 'Extra time the noise remover gets before audio is due.',
    higher: 'Less late audio, more delay.',
    lower: 'Less delay.',
    suggestions: '20 ms (default). Lower it for less delay as long as Advanced shows no late audio.'
  },
  denoise_device: {
    title: 'Run noise removal on',
    desc: 'The part of your computer that does the work. Automatic uses the processor, so your games keep the whole graphics card. On a Mac it uses the graphics part once Inworld is installed.',
    higherTag: 'Graphics card or AI processor (NPU)',
    higher: 'Takes the work off the processor. A second card is best, because games do not use it.',
    lowerTag: 'Processor',
    lower: 'Works on every computer.',
    suggestions: 'Automatic; or your second graphics card or NPU if you have one.'
  }
} satisfies Record<string, ParamClarification>;
