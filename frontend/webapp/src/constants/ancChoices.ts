// What the noise cancelling dialogs offer. The values are the saved texts; a saved one is
// recognised by its `match` part.

/** The reference microphones; Advanced words them shorter. */
export const ANC_REFERENCE_MICS: readonly { value: string; match: string; label: string; shortLabel: string }[] = [
  { value: 'Realtek Audio (Rear Ambient Mic)', match: 'Realtek', label: 'Realtek Audio (Rear Desk Mic facing room)', shortLabel: 'Realtek Audio (Rear Desk Mic)' },
  { value: 'HD Webcam Mic (Room Sensor)', match: 'Webcam', label: 'HD Webcam Mic (Directed away from user)', shortLabel: 'HD Webcam Mic (Room Sensor)' },
  { value: 'Headset Ambient Capsule', match: 'Headset', label: 'Headset Exterior Ambient Capsule (Ear-Cup)', shortLabel: 'Headset Exterior Ambient Capsule' },
  { value: 'Secondary USB Mic', match: 'Secondary', label: 'Secondary USB Condenser Mic (Room Reference)', shortLabel: 'Secondary USB Condenser Mic' },
];

/** Shown while no reference microphone is chosen. */
export const NO_REFERENCE_MIC_LABEL = 'No microphone chosen';

/** The frequency ranges the canceller can work in. */
export const ANC_FILTER_BANDS: readonly { value: string; match: string; label: string }[] = [
  { value: 'Full Band (40 Hz - 8 kHz)', match: 'Full', label: 'Full Band (40 Hz – 8 kHz) — Complete Spectrum' },
  { value: 'Low-Mid (Fans/AC: 40 Hz - 2 kHz)', match: 'Low-Mid', label: 'Low-Mid (40 Hz – 2 kHz) — Continuous Fan & AC Drones' },
  { value: 'Mid-High (Keyboard/Clicks: 500 Hz - 6 kHz)', match: 'Mid-High', label: 'Mid-High (500 Hz – 6 kHz) — Mechanical Keyboard Clatter' },
  { value: 'Low Rumble (Traffic & Sub-bass: 30 Hz - 800 Hz)', match: 'Low Rumble', label: 'Low Rumble (30 Hz – 800 Hz) — Traffic & Sub-bass' },
];
