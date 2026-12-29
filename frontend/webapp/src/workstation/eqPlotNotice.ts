// The one short line on the equalizer plot that says why a curve or the spectrum is missing.
export const PLOT_NOTICE = {
  curveOffline: 'Curve needs the running app',
  curveFailed: 'Curve could not be loaded',
  spectrumFailed: 'Spectrum not available',
  spectrumNoAudio: 'No live audio here',
  spectrumQuiet: 'Waiting for voice',
} as const;

/** The spectrum must be empty this long before the plot says so: pauses between words are normal. */
export const SPECTRUM_QUIET_MS = 2000;

/** What decides which notice the equalizer plot shows. */
export interface PlotState {
  online: boolean;
  curveFailed: boolean;
  showSpectrum: boolean;
  spectrumFailed: boolean;
  spectrumQuiet: boolean;
  /** No audio reaches the equalizer: live audio is off, or the equalizer is not in the chain. */
  spectrumNoAudio: boolean;
}

/** The text for the plot, empty when all is well. A missing curve matters more than the spectrum. */
export function plotNotice(now: PlotState): string {
  if (!now.online) return PLOT_NOTICE.curveOffline;
  if (now.curveFailed) return PLOT_NOTICE.curveFailed;
  if (!now.showSpectrum) return '';
  if (now.spectrumFailed) return PLOT_NOTICE.spectrumFailed;
  if (!now.spectrumQuiet) return '';
  return now.spectrumNoAudio ? PLOT_NOTICE.spectrumNoAudio : PLOT_NOTICE.spectrumQuiet;
}

/** Reports quiet once nothing was visible for SPECTRUM_QUIET_MS, and its end at once. */
export class QuietWatch {
  private readonly onChange: (quiet: boolean) => void;
  private readonly setTimer: (run: () => void, delayMs: number) => number;
  private readonly clearTimer: (id: number) => void;
  private timer: number | null = null;
  private quiet = false;

  /** The timers come from outside, so that tests can replace them. */
  public constructor(
    onChange: (quiet: boolean) => void,
    setTimer: (run: () => void, delayMs: number) => number,
    clearTimer: (id: number) => void
  ) {
    this.onChange = onChange;
    this.setTimer = setTimer;
    this.clearTimer = clearTimer;
  }

  /** Tell whether the latest picture shows anything. */
  public note(visible: boolean): boolean {
    if (visible) return this.stop();
    if (this.quiet || this.timer !== null) return false;
    this.timer = this.setTimer(() => {
      this.timer = null;
      this.change(true);
    }, SPECTRUM_QUIET_MS);
    return true;
  }

  /** Not quiet, and no longer counting. */
  public stop(): boolean {
    if (this.timer !== null) this.clearTimer(this.timer);
    this.timer = null;
    return this.change(false);
  }

  /** Report quiet only when it changed. */
  private change(quiet: boolean): boolean {
    if (quiet === this.quiet) return false;
    this.quiet = quiet;
    this.onChange(quiet);
    return true;
  }
}
