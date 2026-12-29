// The one way the app makes and wakes an audio context.

/** The window of a browser, which may only know the older name of the context. */
interface AudioWindow {
  AudioContext?: typeof AudioContext;
  webkitAudioContext?: typeof AudioContext;
}

/** A new audio context with these options; null when this browser has none. */
export function openAudioContext(options?: AudioContextOptions): AudioContext | null {
  const scope = window as unknown as AudioWindow;
  const Context = scope.AudioContext || scope.webkitAudioContext;
  return Context ? new Context(options) : null;
}

/** Wake a resting context; true when it runs. */
export async function resumeAudioContext(ctx: AudioContext): Promise<boolean> {
  if (ctx.state === 'suspended') await ctx.resume();
  return ctx.state === 'running';
}
