// Which main view is open. The address bar and the tabs always agree.
import { ref } from 'vue';
import { hashOf, parseAppHash, type AppTab } from '../constants/appTabs';

export const activeTab = ref<AppTab>(parseAppHash(window.location.hash));

/** Show this tab and put it in the address. */
export function openAppTab(tab: AppTab): void {
  activeTab.value = tab;
  window.location.hash = hashOf(tab);
}

/** Follow the address, for example after the back button. */
export function followAddress(): void {
  activeTab.value = parseAppHash(window.location.hash);
}
