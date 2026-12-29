// Back to the factory settings.
import { API_PATHS } from '../constants/apiPaths';
import { APP_NOT_RUNNING_TOAST, TOAST_BRIEF_MS, TOAST_LONG_MS } from '../constants/toastConstants';
import { applyReplacedSettings } from './applyReplacedSettings';
import { connection } from './connection';
import { settingsLine } from './requestLine';
import { savedNotLiveText } from './savedNotLive';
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
    const res = await settingsLine(() => apiCall('POST', API_PATHS.settingsReset, {}));
    const data = dataOf(res);
    const notLive = savedNotLiveText(res);
    if (!data || (!isSuccess(res) && !notLive)) {
      showToast(`The settings were not reset. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    await adoptMonitorState(false);
    await applyReplacedSettings(data); // reset also closes the virtual-input stream and the server monitor
    if (notLive) {
      showToast(notLive, 'error', TOAST_LONG_MS);
      return false;
    }
    showToast('↺ Settings reset to factory defaults', 'success', TOAST_BRIEF_MS);
    return true;
  } catch (err) {
    showToast(`The settings were not reset. ${failureText(err)}`, 'error');
    return false;
  }
}
