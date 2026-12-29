// Opens the built page in a hidden browser, in the smallest, a middle and the largest window, and lists what scrolls,
// lies on each other or is cut off:  npm --prefix frontend run check:layout [-- <folder for pictures of the problems>]
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { WIN_BOUNDS } from '../src/constants/pipelineDefaults.ts';
import { DSP_HEALTH_POLL_MS } from '../src/constants/pollingConstants.ts';
import { COMPACT_BELOW } from '../src/constants/windowLayout.ts';
import { findBrowser, HiddenBrowser } from './browser.ts';
import { layoutProblems } from './layoutProblems.ts';
import { BUILT_PAGE, NODES, type Served, servePage, TELEMETRY_EVERY_MS, type WindowSize } from './pageServer.ts';
import { CONNECTING_STATE, rareStates, USUAL_STATE } from './shownStates.ts';

/** Room around the app's window, so that its frame and shadow are in the picture. */
const MARGIN_PX = 48;
const LOAD_LIMIT_MS = 20_000;
const TWO_READINGS_MS = 2 * TELEMETRY_EVERY_MS;
/** The canvas of the graph scrolls where the full-size cards need more room than the window has. */
const CANVAS = '.ra-graph__canvas';
const SIZES: Record<string, WindowSize> = {
  small: { width: WIN_BOUNDS.MIN_W, height: WIN_BOUNDS.MIN_H },
  /** The smallest one with the full layout. */
  middle: COMPACT_BELOW,
  big: { width: WIN_BOUNDS.MAX_W, height: WIN_BOUNDS.MAX_H },
};
const APP = '#ra-app-window';
const STATUS_BAR = '.ra-app-status';
/** The pages by their address. */
const PAGES = { graph: '#ra-page-graph', stats: '#ra-page-stats', compare: '#ra-review-root', settings: '#ra-page-settings' };
type PageName = keyof typeof PAGES;
const SETUPS = '#ra-settings-profile-select';
/** The question of the first start; the setup with a question of its own needs the most room. */
const FIRST_QUESTION = '#ra-profile-modal';
const SETUP_WITH_QUESTION = 'calls_and_care';
const APPLY_SETUP = '#ra-btn-profile-apply';
/** The level of detail that is not the saved one. */
const OTHER_LEVEL = '#ra-settings-mode-toggle [aria-pressed=false]';
/** A list of ten nodes: longer than the window by design. */
const MAY_SCROLL = '#ra-node-dropup-menu';
const DIALOG = '#ra-node-modal-window';
/** The button of the status bar that opens what the app reports (while the app does not answer, the first one), and that dialog. */
const HEALTH_MARK = '#ra-no-answer, #ra-dsp-health-pill';
const HEALTH_DIALOG = '#ra-health-modal';
/** No animations, a count of the requests that wait for their answer, and a way to ask for the state of the app at once. */
const PREPARE = `window.openRequests = 0;
const send = window.fetch.bind(window);
window.fetch = (...request) => {
  window.openRequests += 1;
  return send(...request).finally(() => { window.openRequests -= 1; });
};
const repeat = window.setInterval.bind(window);
window.stateQuestions = [];
window.setInterval = (task, delay, ...rest) => {
  if (delay === ${DSP_HEALTH_POLL_MS}) window.stateQuestions.push(task);
  return repeat(task, delay, ...rest);
};
addEventListener('DOMContentLoaded', () => {
  const style = document.createElement('style');
  style.textContent = '*, *::before, *::after { animation: none !important; transition: none !important; }';
  document.head.append(style);
});`;
/** Problems that wait for their own fix; take a line out with it. */
const KNOWN: RegExp[] = [];
/** Helpers of the steps below, inside the page. */
const HELPERS = `
  const seen = (element) => element.checkVisibility();
  const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  const tick = async () => {
    await frame();
    while (window.openRequests > 0) { await frame(); await frame(); }
  };
  const press = async (element) => { element.click(); await tick(); };
  const tabs = (root) => [...document.querySelectorAll(root + ' [role=tab]')].filter(seen);`;

/** Goes through the page and collects the problems by the place they are at. */
class LayoutCheck {
  readonly problems: string[] = [];
  places = 0;
  private readonly browser: HiddenBrowser;
  private readonly address: string;
  private readonly served: Served;
  private readonly pictures: string | undefined;
  private sizeName = '';

  constructor(browser: HiddenBrowser, address: string, served: Served, pictures: string | undefined) {
    this.browser = browser;
    this.address = address;
    this.served = served;
    this.pictures = pictures;
  }

  /** Check every place in a window of this size. */
  async run(sizeName: string, size: WindowSize): Promise<boolean> {
    this.sizeName = sizeName;
    Object.assign(this.served.size, size);
    await this.browser.resize(size.width + MARGIN_PX, size.height + MARGIN_PX);
    for (const page of ['stats', 'compare', 'settings'] as const) {
      await this.open(page);
      await this.lookAtTabs(page, PAGES[page], PAGES[page]);
    }
    await this.lookAtSetups();
    await this.lookAtFirstQuestion();
    await this.open('graph');
    await this.look('graph', PAGES.graph);
    for (const bar of ['.ra-title-bar', STATUS_BAR]) await this.look(bar.slice(1), bar);
    await this.step(`await press(document.querySelector('#ra-btn-add-node'))`);
    await this.look('add filter menu', MAY_SCROLL);
    await this.step(`await press(document.querySelector('#ra-btn-add-node'))`);
    for (const card of await this.step<string[]>(`return [...document.querySelectorAll('.ra-node')].map(({ id }) => id)`)) {
      await this.step(`await press(document.getElementById('${card}'))`);
      for (const mode of ['Basic', 'Advanced']) {
        const hasMode = await this.step<boolean>(`const tab = tabs('${DIALOG}').find((one) => one.textContent.trim() === '${mode}');
          if (tab) await press(tab); return Boolean(tab);`);
        if (hasMode || mode === 'Basic') await this.lookAtTabs(`${card} ${mode}`, `${DIALOG} .ra-subtabs`, DIALOG);
      }
      await this.step(`document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await tick()`);
    }
    return this.lookAtRareStates();
  }

  /** The cards and the status bar while something is wrong. */
  private async lookAtRareStates(): Promise<boolean> {
    for (const [i, [name, shown]] of rareStates(NODES).entries()) {
      this.served.shown = shown;
      if (i === 0) await this.open('graph');
      // Live values that are still on their way would say that the app answers.
      else await this.step(`await new Promise((done) => setTimeout(done, ${TELEMETRY_EVERY_MS})); for (const ask of window.stateQuestions) ask(); await tick()`);
      await this.look(`graph with ${name}`, PAGES.graph);
      await this.look(`status bar with ${name}`, STATUS_BAR);
      const hasReport = await this.step<boolean>(`const mark = document.querySelector('${HEALTH_MARK}');
        if (!seen(mark)) return false; await press(mark); return true;`);
      if (!hasReport) continue;
      await this.look(`report with ${name}`, HEALTH_DIALOG);
      await this.step(`document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await tick()`);
    }
    this.served.shown = USUAL_STATE;
    return true;
  }

  /** The status bar before the first answer. */
  async lookAtStart(): Promise<boolean> {
    this.sizeName = 'first';
    this.served.shown = CONNECTING_STATE;
    await this.browser.resize(WIN_BOUNDS.DEFAULT_W + MARGIN_PX, WIN_BOUNDS.DEFAULT_H + MARGIN_PX);
    await this.browser.show(`${this.address}#graph`);
    await this.step(`while (!document.querySelector('${STATUS_BAR}')) await frame(); await document.fonts.ready; await frame()`);
    await this.look('status bar while connecting', STATUS_BAR);
    this.served.shown = USUAL_STATE;
    return true;
  }

  /** Every setup has a text of its own on the settings page, which is open; a new level of detail adds its notice. */
  private async lookAtSetups(): Promise<boolean> {
    await this.step(`await press(tabs('${PAGES.settings}')[0] ?? document.body)`);
    await this.step(`await press(document.querySelector('${OTHER_LEVEL}'))`);
    const setups = await this.step<string[]>(`return [...document.querySelector('${SETUPS}').options].map(({ value }) => value)`);
    for (const setup of setups) {
      await this.step(`const list = document.querySelector('${SETUPS}'); list.value = '${setup}';
        list.dispatchEvent(new Event('change', { bubbles: true })); await tick();`);
      await this.look(`settings with ${setup}`, PAGES.settings);
    }
    return true;
  }

  /** The question of the first start shows every setup at once, whatever else it has to say. */
  private async lookAtFirstQuestion(): Promise<boolean> {
    Object.assign(this.served, { setup: '', hasWeakMic: true });
    await this.open('graph');
    await this.look('first question', FIRST_QUESTION);
    await this.step(`await press(document.querySelector('#ra-card-profile-${SETUP_WITH_QUESTION}'))`);
    await this.look('first question with a setup', FIRST_QUESTION);
    this.served.setup = SETUP_WITH_QUESTION;
    await this.step(`await press(document.querySelector('${APPLY_SETUP}'))`);
    await this.look('first question answered', FIRST_QUESTION);
    this.served.hasWeakMic = false;
    return true;
  }

  /** Load the page anew and wait until its settings and fonts are there. */
  private async open(page: PageName): Promise<boolean> {
    await this.browser.show(`${this.address}#${page}`);
    const width = SIZES[this.sizeName].width;
    return this.step(`const start = Date.now();
      while (document.querySelector('${APP}')?.offsetWidth !== ${width} || !document.querySelector('${PAGES[page]}')) {
        if (Date.now() - start > ${LOAD_LIMIT_MS}) throw new Error('The page did not load');
        await new Promise((done) => setTimeout(done, 20));
      }
      await document.fonts.ready; await tick();
      // The live values come over a stream of their own.
      await new Promise((done) => setTimeout(done, ${TWO_READINGS_MS})); return true;`);
  }

  /** Run code in the page, with the helpers at hand, and return its value. */
  private step<Value = boolean>(code: string): Promise<Value> {
    return this.browser.evaluate<Value>(`(async () => { ${HELPERS} ${code} })()`);
  }

  /** Check a place with each of the tabs in `tabsIn`, or once when there are none. */
  private async lookAtTabs(place: string, tabsIn: string, root: string): Promise<boolean> {
    const labels = await this.step<string[]>(`return tabs('${tabsIn}').map((tab) => tab.textContent.trim())`);
    for (const [i, label] of labels.entries()) {
      await this.step(`await press(tabs('${tabsIn}')[${i}])`);
      await this.look(`${place} ${label}`, root);
    }
    return labels.length > 0 || this.look(place, root);
  }

  private async look(place: string, root: string): Promise<boolean> {
    const name = `${this.sizeName} ${place}`;
    const found = await this.browser.evaluate<string[]>(`(${layoutProblems.toString()})('${root}', '${this.sizeName === 'middle' ? `${MAY_SCROLL}, ${CANVAS}` : MAY_SCROLL}')`);
    this.places += 1;
    this.problems.push(...found.map((problem) => `${name}: ${problem}`));
    if (this.pictures && found.length > 0) writeFileSync(join(this.pictures, `${name.replaceAll(' ', '-')}.png`), await this.browser.picture());
    return true;
  }
}

/** Run the check; returns the exit code. */
async function main(pictures: string | undefined): Promise<number> {
  const program = findBrowser();
  if (!program) {
    console.log('SKIPPED: no Edge or Chrome found. LAYOUT_CHECK_BROWSER can name the program of one.');
    return 0;
  }
  if (!existsSync(join(BUILT_PAGE, 'index.html'))) {
    console.error('The page is not built: python tools/frontend_builder/__init__.py webapp');
    return 1;
  }
  if (pictures) mkdirSync(pictures, { recursive: true });
  const start = Date.now();
  const served: Served = { size: { width: 0, height: 0 }, shown: USUAL_STATE, setup: SETUP_WITH_QUESTION, hasWeakMic: false };
  const { server, address } = await servePage(served);
  let browser: HiddenBrowser | null = null;
  try {
    browser = await HiddenBrowser.open(program);
    await browser.runFirst(PREPARE);
    const check = new LayoutCheck(browser, address, served, pictures);
    for (const [name, wanted] of Object.entries(SIZES)) await check.run(name, wanted);
    await check.lookAtStart();
    const news = check.problems.filter((problem) => !KNOWN.some((known) => known.test(problem)));
    for (const problem of news) console.log(problem);
    const seconds = ((Date.now() - start) / 1000).toFixed(1);
    console.log(`${check.places} places, ${news.length} problems, ${check.problems.length - news.length} known, ${seconds} s, ${await browser.version()}`);
    return news.length > 0 ? 1 : 0;
  } finally {
    await browser?.close();
    server.closeAllConnections();
    server.close();
  }
}

process.exitCode = await main(process.argv[2]);
