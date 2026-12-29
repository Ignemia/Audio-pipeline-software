// The usage profiles of the app: reading the choices and sending the chosen one.
import { apiCall, dataOf, isSuccess } from './wsHttp';

export const PROFILES_URL = '/api/profiles';

/** One answer to what the app is used for. */
export interface UsageProfile {
  id: string;
  title: string;
  text: string;
  asks_for_earbuds: boolean;
}

/** The choices and the saved answer; an empty answer was never given. */
export interface ProfileListing {
  profiles: UsageProfile[];
  current: string;
}

/** Ask for the choices; null when the app does not give them. */
export async function requestProfiles(): Promise<ProfileListing | null> {
  try {
    const res = await apiCall('GET', PROFILES_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data || !Array.isArray(data.profiles)) return null;
    return { profiles: data.profiles as UsageProfile[], current: String(data.current ?? '') };
  } catch {
    return null;
  }
}

/** Send a choice. Throws when the app does not answer. */
export async function postProfileChoice(body: { profile: string; earbuds?: boolean }): ReturnType<typeof apiCall> {
  return apiCall('POST', `${PROFILES_URL}/apply`, body);
}
