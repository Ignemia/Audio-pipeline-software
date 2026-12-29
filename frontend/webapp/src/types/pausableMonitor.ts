/** A monitor that can wait while another sound plays. */
export interface PausableMonitor {
  isMonitorPlaying: () => boolean;
  pauseMonitor: () => Promise<void>;
  resumeMonitorIfAllowed: () => Promise<void>;
}
