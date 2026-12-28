import { createApp } from 'vue';
import AppWorkstation from './AppWorkstation.vue';
import { selectFace } from './workstation/selectFace';
import './styles/workstation.styl';

createApp(AppWorkstation).directive('select-face', selectFace).mount('#ra-workstation-root');
