// Plain-language texts of the AI Denoise popup.
import type { DenoiseStatus } from '../../workstation/denoiseApi';
import { denoiseEngineName } from '../../constants/denoiseConstants';

export function statusHeadline(status: DenoiseStatus | null): string {
  if (!status) return 'Checking your graphics card…';
  if (status.node.health === 'not_built') return 'AI Denoise is not part of this pipeline.';
  if (status.node.health === 'missing_model') return 'Noise removal is not active yet. Download a model to start.';
  if (status.node.health === 'dry') return 'Noise removal paused: the PC can\'t keep up. Your microphone is passing through.';
  if (status.node.health === 'warming_up') return 'Starting the noise remover…';
  if (status.node.health === 'running') return `Running ${denoiseEngineName(status.node.engine)}.`;
  return status.node.message || 'Noise removal is off.';
}

export function gpuLine(status: DenoiseStatus | null): string {
  if (!status) return '';
  if (!status.gpu) return 'No graphics card found; noise removal would run on the processor.';
  const first = status.recommended[0];
  return `${status.gpu.name} · Best match: ${denoiseEngineName(first ?? 'dpdfnet2')}.`;
}

export function modelSize(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function inworldLine(status: DenoiseStatus): string {
  if (status.inworld.usable) return `Installed${status.inworld.version ? ` (${status.inworld.version})` : ''} and usable on this card.`;
  if (status.tier !== 'high_nvidia') return 'Inworld needs a high-end NVIDIA card (RTX 5060 Ti or better). DPDFNet is used instead.';
  return status.inworld.reason || 'Not installed.';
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
    : 'One model stays loaded for the whole session. Choosing another one restarts the app when you save.';
}
