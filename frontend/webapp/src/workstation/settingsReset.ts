// Back to the factory settings.
import { API_PATHS } from '../constants/apiPaths';
import { APP_NOT_RUNNING_TOAST, TOAST_BRIEF_MS } from '../constants/toastConstants';
import { applyReplacedSettings } from './applyReplacedSettings';
import { showToast } from './toast';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { bridge } from './wsState';
import { player, syncPlayerFlag } from './wsTransport';

/** Put the app back to its factory settings and show them. */
export async function resetAllSettings(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'reset the settings'), 'error');
    return false;
  }
  try {
    const res = await apiCall('POST', API_PATHS.settingsReset, {});
    const data = dataOf(res);
    if (!res.ok || !isSuccess(res) || !data) {
      showToast(`The settings were not reset. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    if (player.isPlaying()) await player.stop();
    bridge.monitorEnabled = false;
    syncPlayerFlag();
    await applyReplacedSettings(data); // reset also closes the virtual-input stream and the server monitor
    showToast('↺ Settings reset to factory defaults', 'success', TOAST_BRIEF_MS);
    return true;
  } catch (err) {
    showToast(`The settings were not reset. ${failureText(err)}`, 'error');
    return false;
  }
}
