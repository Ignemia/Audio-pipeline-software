// Plain-language texts of the AI Denoise popup.
import type { DenoiseDevice, DenoiseModel, DenoiseStatus } from '../../workstation/denoiseApi';
import { DENOISE_TROUBLED, denoiseEngineName } from '../../constants/denoiseConstants';
import { DENOISE_FAIL_LABEL } from '../../constants/settingLabels';

const NPU_NEEDS_DOWNLOAD = 'The AI processor needs an extra download first.';
export const NPU_HINT_ON_MODELS_TAB = `${NPU_NEEDS_DOWNLOAD} The command is on the Models tab.`;
export const NPU_HINT_RUN_COMMAND = `${NPU_NEEDS_DOWNLOAD} Run this command in the app folder:`;

/** The text with exactly one full stop at its end. */
const sentence = (text: string): string => `${text.replace(/\.$/, '')}.`;

/** One sentence about what happens now; isMuted is the "can't keep up" choice Mute. */
export function statusHeadline(status: DenoiseStatus | null, isMuted: boolean, isOffline: boolean): string {
  if (isOffline) return 'The app is not answering. Check that it is still running.';
  if (!status) return 'Checking your computer…';
  const { health, engine, asleep, message } = status.node;
  const voice = isMuted ? 'Your microphone is muted.' : 'Your microphone is passing through.';
  if (health === 'not_built') return 'AI Denoise is not part of this pipeline.';
  if (health === 'missing_model') return `Noise removal is not active. ${sentence(message || 'Download a model to start')} Your microphone is passing through.`;
  if (health === 'dry') return `Noise removal paused: the PC can't keep up. ${voice}`;
  // Without a loaded model the microphone always passes through.
  if (health === 'fault') return `${sentence(message || 'Noise removal has a problem')} ${engine ? voice : 'Your microphone is passing through.'} Restart the app or pick another model.`;
  if (health === 'warming_up') return 'Starting the noise remover…';
  if (health === 'running') return asleep ? 'Resting while you are silent.' : `Running ${denoiseEngineName(engine)}.`;
  return sentence(message || 'Noise removal is off');
}

/** The same sentence while no noise is removed although it should be; else empty. */
export function troubleText(status: DenoiseStatus | null, isMuted: boolean, isOffline: boolean): string {
  const isTroubled = !isOffline && DENOISE_TROUBLED.some((health) => health === status?.node.health);
  return isTroubled ? statusHeadline(status, isMuted, isOffline) : '';
}

/** Which model runs on which device. */
export function deviceLine(status: DenoiseStatus | null): string {
  if (!status || !status.node.engine) return '';
  const where = status.node.device === 'cpu' || !status.node.device_name ? 'the processor' : status.node.device_name;
  const games = status.node.on_game_card ? ', the card your games use' : '';
  return `${denoiseEngineName(status.node.engine)} on ${where}${games}.`;
}

/** Advice to add a Speech Gate so that the model can rest. */
export function restLine(status: DenoiseStatus | null): string {
  if (!status || status.node.health !== 'running' || status.node.speech_gate_first) return '';
  return 'Put a Speech Gate before AI Denoise and the model rests while you are silent.';
}

/** Why the suggested device is a good choice. */
export function recommendation(device: DenoiseDevice): string {
  return device.kind === 'npu'
    ? `This computer has an AI processor (${device.name}). It can remove noise without using your processor or graphics card.`
    : `${device.name} is not used by your games. It can run a noise remover without slowing them down.`;
}

/** The failed downloads, one line per reason with the models it stopped. */
export function failedDownloads(models: DenoiseModel[]): string[] {
  const byReason = new Map<string, string[]>();
  for (const model of models.filter((item) => item.state === 'failed')) {
    byReason.set(model.error, [...(byReason.get(model.error) ?? []), model.title]);
  }
  return [...byReason].map(([reason, titles]) => `${titles.join(', ')}: ${reason}`);
}

/** Whether Inworld is installed, and if not, why. */
export function inworldLine(status: DenoiseStatus): string {
  if (status.inworld.installed) return `Installed${status.inworld.version ? ` (${status.inworld.version})` : ''}.`;
  const reason = sentence(status.inworld.reason || 'Not installed');
  return status.inworld.install_command ? `${reason} To install it, run this command in the app folder:` : reason;
}

/** Why GPU priority is on or off by default. */
export function priorityWhy(demanding: boolean): string {
  return demanding
    ? 'On by default because this model needs the graphics card many times a second. If it has to wait behind your game, your voice arrives late.'
    : 'Off by default because this model is light enough to rarely need it.';
}

/** What the current GPU priority choice does. */
export function priorityEffect(isPrioritized: boolean): string {
  return isPrioritized
    ? 'Noise removal goes first on the graphics card. Your voice has the best chance of staying clean while you play, but your game and other programs on that card may lose some frame rate or stutter.'
    : `Your game goes first on the graphics card. When that card is fully busy, parts of your voice may come through unfiltered, or be muted (see "${DENOISE_FAIL_LABEL}" in Advanced).`;
}

/** Whether the choice needs a restart, or why the restart was refused. */
export function restartHint(needed: boolean, problem: string): string {
  if (problem) return `${sentence(problem)} The new choice is not running yet.`;
  return needed
    ? 'The app restarts when you save this choice. Your microphone pauses for a few seconds.'
    : 'One model stays loaded for the whole session. Another model or device restarts the app when you save.';
}
