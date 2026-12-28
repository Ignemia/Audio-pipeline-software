// Two sounds at once cannot be compared: the live monitor waits while another one plays.

export interface PausableMonitor {
  isMonitorPlaying: () => boolean;
  pauseMonitor: () => Promise<void>;
  resumeMonitorIfAllowed: () => Promise<void>;
}

/** Tell it when the other sound starts and ends; only a monitor it paused is resumed. */
export function createSpeakerShare(monitor: PausableMonitor): (isOtherPlaying: boolean) => Promise<void> {
  let isPaused = false;
  return async (isOtherPlaying: boolean): Promise<void> => {
    if (isOtherPlaying && monitor.isMonitorPlaying()) {
      isPaused = true;
      await monitor.pauseMonitor();
    } else if (!isOtherPlaying && isPaused) {
      isPaused = false;
      await monitor.resumeMonitorIfAllowed();
    }
  };
}
