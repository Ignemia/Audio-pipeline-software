export type SettingsSection = 'preset' | 'devices' | 'buffer' | 'storage' | 'computer';

export const SETTINGS_SECTIONS: readonly { id: SettingsSection; label: string }[] = [
  { id: 'preset', label: 'Preset' },
  { id: 'devices', label: 'Devices' },
  { id: 'buffer', label: 'Buffer' },
  { id: 'storage', label: 'Storage' },
  { id: 'computer', label: 'Your PC' },
];

/** The smallest window that shows all sections at once; only "Your PC" stays behind its button there. */
export const SETTINGS_ONE_PAGE = { minWidth: 1100, minHeight: 800 };
