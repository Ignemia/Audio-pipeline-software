// Back to the factory settings.
import { API_PATHS } from '../constants/apiPaths';
import { APP_NOT_RUNNING_TOAST, TOAST_BRIEF_MS } from '../constants/toastConstants';
import { applyReplacedSettings, replaceSettings } from './applyReplacedSettings';
import { connection } from './connection';
import { isSaved, tellNotLive } from './savedNotLive';
import { showToast } from './toast';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { adoptMonitorState } from './wsTransport';

/** Put the app back to its factory settings and show them. */
export async function resetAllSettings(): Promise<boolean> {
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'reset the settings'), 'error');
    return false;
  }
  try {
    const res = await replaceSettings(() => apiCall('POST', API_PATHS.settingsReset, {}), async (data) => {
      await adoptMonitorState(false); // reset also closes the virtual-input stream and the server monitor
      return applyReplacedSettings(data);
    });
    if (!dataOf(res) || !isSaved(res)) {
      showToast(`The settings were not reset. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    if (!tellNotLive(res)) showToast('↺ Settings reset to factory defaults', 'success', TOAST_BRIEF_MS);
    return isSuccess(res);
  } catch (err) {
    showToast(`The settings were not reset. ${failureText(err)}`, 'error');
    return false;
  }
}
