import { createApp } from 'vue';
import AppWorkstation from './AppWorkstation.vue';
import './styles/ws-1-shell-canvas-nodes.styl';
import './styles/ws-2-topbar-modals.styl';
import './styles/ws-3-eq-forms.styl';
import './styles/ws-4-dynamics-denoise-dropup.styl';
import './styles/ws-5-live-monitor-aec.styl';
import './styles/ws-6-telemetry-health.styl';
import './styles/ws-7-output-routing.styl';
import './styles/ws-8-eq-faders.styl';
import './styles/ws-9-eq-presets.styl';

createApp(AppWorkstation).mount('#ra-workstation-root');
