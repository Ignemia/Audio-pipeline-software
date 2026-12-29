// Drives the Edge or Chrome of this computer without a window, over its DevTools protocol, so that no
// package has to be installed. It gets an empty profile of its own, which is deleted at the end.
import { spawn, type ChildProcess } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

/** Set this to the program of another Chromium browser. */
const BROWSER_VARIABLE = 'LAYOUT_CHECK_BROWSER';
const WINDOWS_PROGRAMS = ['Microsoft/Edge/Application/msedge.exe', 'Google/Chrome/Application/chrome.exe'];
const OTHER_PROGRAMS = [
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
];
const START_LIMIT_MS = 30_000;
const FLAGS = [
  '--headless=new', '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check', '--disable-extensions',
  '--disable-background-networking', '--disable-sync', '--mute-audio', '--disable-gpu', '--force-device-scale-factor=1', 'about:blank',
];

interface Reply { id?: number; result?: Record<string, unknown>; error?: { message: string } }
interface Waiting { done: (result: Record<string, unknown>) => void; fail: (reason: Error) => void }

/** The browser program to use, or null when there is none. */
export function findBrowser(): string | null {
  const asked = process.env[BROWSER_VARIABLE];
  if (asked) return existsSync(asked) ? asked : null;
  const folders = [process.env['ProgramFiles(x86)'], process.env.ProgramFiles, process.env.LOCALAPPDATA].filter((folder) => folder !== undefined);
  const installed = WINDOWS_PROGRAMS.flatMap((program) => folders.map((folder) => join(folder, program)));
  return [...installed, ...OTHER_PROGRAMS].find((program) => existsSync(program)) ?? null;
}

/** The address the browser prints once it takes commands. */
function commandAddress(program: ChildProcess): Promise<string> {
  return new Promise((done, fail) => {
    let output = '';
    const limit = setTimeout(() => fail(new Error(`The browser did not start: ${output}`)), START_LIMIT_MS);
    program.once('error', fail);
    program.stderr?.on('data', (text: Buffer) => {
      output += text.toString();
      const address = /ws:\/\/\S+/.exec(output)?.[0];
      if (!address) return;
      clearTimeout(limit);
      done(address);
    });
  });
}

/** A browser without a window that shows one page. */
export class HiddenBrowser {
  private readonly program: ChildProcess;
  private readonly profile: string;
  private readonly socket: WebSocket;
  private readonly waiting = new Map<number, Waiting>();
  private session: string | undefined;
  private lastId = 0;

  private constructor(program: ChildProcess, profile: string, socket: WebSocket) {
    this.program = program;
    this.profile = profile;
    this.socket = socket;
    socket.onmessage = ({ data }) => this.take(JSON.parse(String(data)) as Reply);
  }

  /** Start the browser at this path, without a window and with an empty profile, and connect to its page. */
  static async open(path: string): Promise<HiddenBrowser> {
    const profile = mkdtempSync(join(tmpdir(), 'layout-check-'));
    const program = spawn(path, [...FLAGS, `--user-data-dir=${profile}`], { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
    let socket: WebSocket;
    try {
      socket = new WebSocket(await commandAddress(program));
      await new Promise((done, fail) => {
        socket.onopen = done;
        socket.onerror = () => fail(new Error('The browser refused the connection'));
      });
    } catch (problem) {
      program.kill();
      throw problem;
    }
    const browser = new HiddenBrowser(program, profile, socket);
    const { targetInfos } = await browser.send('Target.getTargets') as { targetInfos: Array<{ type: string; targetId: string }> };
    const targetId = targetInfos.find(({ type }) => type === 'page')?.targetId;
    browser.session = String((await browser.send('Target.attachToTarget', { targetId, flatten: true })).sessionId);
    return browser;
  }

  /** The browser's version, for the report. */
  async version(): Promise<string> {
    return String((await this.send('Browser.getVersion')).product);
  }

  /** Give the page a window of this size, in pixels. */
  async resize(width: number, height: number): Promise<boolean> {
    await this.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    return true;
  }

  /** Run this script in every page before its own ones. */
  async runFirst(source: string): Promise<boolean> {
    await this.send('Page.enable');
    await this.send('Page.addScriptToEvaluateOnNewDocument', { source });
    return true;
  }

  /** Load the page at this address anew. */
  async show(address: string): Promise<boolean> {
    // The same address with another hash would not load the page again.
    await this.send('Page.navigate', { url: 'about:blank' });
    await this.send('Page.navigate', { url: address });
    return true;
  }

  /** The value of an expression in the page; a promise is waited for. */
  async evaluate<Value>(expression: string): Promise<Value> {
    const answer = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    const problem = answer.exceptionDetails as { text: string; exception?: { description?: string } } | undefined;
    if (problem) throw new Error(problem.exception?.description ?? problem.text);
    return (answer.result as { value: Value }).value;
  }

  /** A picture of the page as PNG. */
  async picture(): Promise<Buffer> {
    return Buffer.from(String((await this.send('Page.captureScreenshot', { format: 'png' })).data), 'base64');
  }

  /** End the browser and delete its profile. */
  async close(): Promise<boolean> {
    const ended = new Promise((done) => this.program.once('exit', done));
    this.session = undefined;
    this.send('Browser.close').catch(() => this.program.kill());
    await ended;
    rmSync(this.profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
    return true;
  }

  /** Send a command to the browser; the promise holds its result, or fails with its error. */
  private send(method: string, params: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
    const id = ++this.lastId;
    return new Promise((done, fail) => {
      this.waiting.set(id, { done, fail });
      this.socket.send(JSON.stringify({ id, method, params, sessionId: this.session }));
    });
  }

  /** Hand a reply of the browser to the command that waits for it. */
  private take({ id, result, error }: Reply): void {
    const waiting = this.waiting.get(id ?? 0);
    if (!waiting) return;
    this.waiting.delete(id ?? 0);
    if (error) waiting.fail(new Error(error.message));
    else waiting.done(result ?? {});
  }
}
