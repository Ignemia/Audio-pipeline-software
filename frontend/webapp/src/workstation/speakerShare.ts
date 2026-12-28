// Two sounds at once cannot be compared: the live monitor waits while another one plays.

/** A monitor that can wait while another sound plays. */
export interface PausableMonitor {
  isMonitorPlaying: () => boolean;
  pauseMonitor: () => Promise<void>;
  resumeMonitorIfAllowed: () => Promise<void>;
}

/** Tell it when the other sound starts and ends; only a monitor it paused is resumed. */
export function createSpeakerShare(monitor: PausableMonitor): (isOtherPlaying: boolean) => Promise<void> {
  let isPaused = false;
  let queue: Promise<void> = Promise.resolve();
  return (isOtherPlaying: boolean): Promise<void> => {
    /** Pause or resume the monitor until it matches what is wanted. */
    const step = async (): Promise<void> => {
      if (isOtherPlaying && !isPaused && monitor.isMonitorPlaying()) {
        isPaused = true;
        await monitor.pauseMonitor();
      } else if (!isOtherPlaying && isPaused) {
        isPaused = false;
        await monitor.resumeMonitorIfAllowed();
      }
    };
    const next = queue.then(step, step);
    queue = next.catch(() => {});
    return next;
  };
}
