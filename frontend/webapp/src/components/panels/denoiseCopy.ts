// Plain-language texts of the AI Denoise popup.
import type { DenoiseDevice, DenoiseStatus } from '../../workstation/denoiseApi';
import { denoiseEngineName } from '../../constants/denoiseConstants';

export function statusHeadline(status: DenoiseStatus | null): string {
  if (!status) return 'Checking your computer…';
  if (status.node.health === 'not_built') return 'AI Denoise is not part of this pipeline.';
  if (status.node.health === 'missing_model') return 'Noise removal is not active yet. Download a model to start.';
  if (status.node.health === 'dry') return 'Noise removal paused: the PC can\'t keep up. Your microphone is passing through.';
  if (status.node.health === 'warming_up') return 'Starting the noise remover…';
  if (status.node.health === 'running') return status.node.asleep ? 'Resting while you are silent.' : `Running ${denoiseEngineName(status.node.engine)}.`;
  return status.node.message || 'Noise removal is off.';
}

export function deviceLine(status: DenoiseStatus | null): string {
  if (!status || !status.node.engine) return '';
  const where = status.node.device === 'cpu' || !status.node.device_name ? 'the processor' : status.node.device_name;
  const games = status.node.on_game_card ? ', the card your games use' : '';
  return `${denoiseEngineName(status.node.engine)} on ${where}${games}.`;
}

export function restLine(status: DenoiseStatus | null): string {
  if (!status || status.node.health !== 'running' || status.node.speech_gate_first) return '';
  return 'Put a Speech Gate before AI Denoise and the model rests while you are silent.';
}

export function recommendation(device: DenoiseDevice): string {
  return device.kind === 'npu'
    ? `This computer has an AI processor (${device.name}). It can remove noise without using your processor or graphics card.`
    : `${device.name} is not used by your games. It can run a noise remover without slowing them down.`;
}

export function modelSize(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function inworldLine(status: DenoiseStatus): string {
  if (status.inworld.installed) return `Installed${status.inworld.version ? ` (${status.inworld.version})` : ''}.`;
  return `${(status.inworld.reason || 'Not installed').replace(/\.$/, '')}. To install it, run this command in the app folder:`;
}

export function priorityWhy(demanding: boolean): string {
  return demanding
    ? 'On by default because this model needs the graphics card many times a second. If it has to wait behind your game, your voice arrives late.'
    : 'Off by default because this model is light enough to rarely need it.';
}

export function priorityEffect(on: boolean): string {
  return on
    ? 'Noise removal goes first. Your voice has the best chance of staying clean while you play, but your game and other programs using the graphics card may lose some frame rate or stutter.'
    : 'Your game goes first. When it keeps the card fully busy, parts of your voice may come through unfiltered, or be muted (see "When the PC can\'t keep up" in Advanced).';
}

export function restartHint(needed: boolean): string {
  return needed
    ? 'The app restarts when you save this choice. Your microphone pauses for a few seconds.'
    : 'One model stays loaded for the whole session. Another model or device restarts the app when you save.';
}
