// The address of the former comparison page. Old links and bookmarks open the same recording in the Compare tab.
import { compareHash } from './constants/appTabs';

window.location.replace(`index.html${compareHash(new URLSearchParams(window.location.search).get('id'))}`);
