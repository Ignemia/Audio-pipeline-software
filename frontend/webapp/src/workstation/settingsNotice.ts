// Tells the user once what the app has to say about the start and the settings: that they were updated, came
// from a newer version of the app, or that something did not work.
import { API_PATHS } from '../constants/apiPaths';
import { TOAST_NOTICE_MS, TOAST_WARNINGS_MAX } from '../constants/toastConstants';
import { readStored, writeStored } from './safeStorage';
import { readWarnings } from './serverState';
import { showToast } from './toast';
import { fetchData } from './wsHttp';

const SEEN_KEY = 'ra.settings.notice';
const SEEN_WARNINGS_KEY = 'ra.settings.warnings';

/** The warnings that were there at the last look; null before the first one. Counts also with storage blocked. */
let lastWarnings: string[] | null = null;

/** Marks the notice as seen; true for the first claim only. With storage blocked: rather twice than never. */
function claimNotice(notice: string): boolean {
  if (readStored(SEEN_KEY) === notice) return false;
  writeStored(SEEN_KEY, notice);
  return true;
}

/** The warnings of the last look before this page was opened. */
function readSeenWarnings(): string[] {
  try {
    return readWarnings({ warnings: JSON.parse(readStored(SEEN_WARNINGS_KEY) ?? '[]') });
  } catch {
    return [];
  }
}

/** Marks these warnings as seen and gives the new ones. One that went away and comes back is new again. */
function claimWarnings(warnings: string[]): string[] {
  const seen = lastWarnings ?? readSeenWarnings();
  lastWarnings = [...warnings];
  if (warnings.join('\n') !== seen.join('\n')) writeStored(SEEN_WARNINGS_KEY, JSON.stringify(warnings));
  return warnings.filter((warning) => !seen.includes(warning));
}

/** The first warnings as sentences, and how many more there are. */
function warningsText(warnings: string[]): string {
  const sentences = warnings.slice(0, TOAST_WARNINGS_MAX).map((warning) => (/[.!?]$/.test(warning) ? warning : `${warning}.`));
  const more = warnings.length - sentences.length;
  return [...sentences, ...(more > 0 ? [`And ${more} more.`] : [])].join(' ');
}

/** Show the warnings that were not there at the last look; true when there were some. */
export function tellNewWarnings(warnings: string[]): boolean {
  const fresh = claimWarnings(warnings);
  return fresh.length > 0 && showToast(warningsText(fresh), 'error', TOAST_NOTICE_MS);
}

/** Show the server's settings notice and its new warnings once, in one message; true when it was shown. */
export async function showSettingsNotice(): Promise<boolean> {
  const data = await fetchData(API_PATHS.settings);
  if (!data) return false;
  const status = data.settings_status as Record<string, unknown> | undefined;
  const notice = typeof status?.notice === 'string' ? status.notice : '';
  const fresh = claimWarnings(readWarnings(status)).filter((warning) => !notice.includes(warning));
  const news = notice && claimNotice(notice) ? [notice] : [];
  if (fresh.length > 0) news.push(warningsText(fresh));
  return news.length > 0 && showToast(news.join(' '), fresh.length > 0 ? 'error' : 'plain', TOAST_NOTICE_MS);
}
