// Browser audio output devices for the live monitor (KD-006).
export interface MonitorOutputDevice {
  deviceId: string;
  label: string;
  groupId: string;
}

export interface MonitorOutputListing {
  devices: MonitorOutputDevice[];
  labelsHidden: boolean; // Chromium hides names/IDs until the page has a media permission
}
