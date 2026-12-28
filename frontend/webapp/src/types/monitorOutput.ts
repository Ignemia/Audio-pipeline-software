// Browser audio output devices for the live monitor (KD-006).
/** One audio output of the browser. */
export interface MonitorOutputDevice {
  deviceId: string;
  label: string;
  groupId: string;
}

/** The outputs the browser reports. */
export interface MonitorOutputListing {
  devices: MonitorOutputDevice[];
  labelsHidden: boolean; // Chromium hides names/IDs until the page has a media permission
}
