import { createApp } from 'vue';
import RaAppWorkstation from './RaAppWorkstation.vue';
import { selectFace } from './workstation/selectFace';
import './styles/workstation.styl';

createApp(RaAppWorkstation).directive('select-face', selectFace).mount('#ra-workstation-root');
