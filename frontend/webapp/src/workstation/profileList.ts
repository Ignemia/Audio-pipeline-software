// The ready-made setups of the app and the saved choice. The app decides when a setup is no longer in use.
import { reactive } from 'vue';
import { CUSTOM_PROFILE_LABEL, CUSTOM_PROFILE_TEXT } from '../constants/profileText';
import { requestProfiles, type UsageProfile } from './profilesApi';

/** The answer "I keep my settings"; also what is saved once a filter of a setup was changed. */
export const PROFILE_SKIPPED = 'skipped';
const NOT_ASKED = '';

export const profileStore = reactive({
  open: false,
  busy: false,
  /** The saved answer; empty while the question was never answered. */
  current: NOT_ASKED,
  profiles: [] as UsageProfile[],
});

/** Read the choices and the saved answer into the store. */
export async function loadProfiles(): Promise<boolean> {
  const listing = await requestProfiles();
  if (!listing) return false;
  profileStore.profiles = listing.profiles;
  profileStore.current = listing.current;
  return true;
}

/** True for the answers that name no setup: the page shows "Custom" for them. */
export function isCustom(id: string): boolean {
  return id === NOT_ASKED || id === PROFILE_SKIPPED;
}

/** The setup with this id; undefined for "Custom". */
export function findProfile(id: string): UsageProfile | undefined {
  return profileStore.profiles.find((profile) => profile.id === id);
}

/** The setups and "Custom", for a list on the page. */
export function profileOptions(): Array<{ value: string; label: string }> {
  const setups = profileStore.profiles.map(({ id, title }) => ({ value: id, label: title }));
  return [...setups, { value: PROFILE_SKIPPED, label: CUSTOM_PROFILE_LABEL }];
}

/** The name the page shows for an answer. */
export function profileTitle(id: string): string {
  return findProfile(id)?.title ?? CUSTOM_PROFILE_LABEL;
}

/** What the page says about an answer. */
export function profileText(id: string): string {
  return findProfile(id)?.text ?? CUSTOM_PROFILE_TEXT;
}

/** A filter was changed and saved: ask whether the setup it belonged to is still in use. */
export function followChangedFilter(): void {
  if (!isCustom(profileStore.current)) void loadProfiles();
}
