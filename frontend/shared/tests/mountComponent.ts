// Puts a component on a page made of plain objects, so that a test can read it and press its controls.
// Import it after the file that makes the window (appHarness.ts, deckPage.ts), and the component with `await import`.
import { registerHooks } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createRenderer, type Component } from 'vue';
import { compileScript, parse } from 'vue/compiler-sfc';

registerHooks({
  /** A .vue file becomes a module with its template inside the setup function. */
  load(url, context, next) {
    if (!url.endsWith('.vue')) return next(url, context);
    const filename = fileURLToPath(url);
    const { descriptor } = parse(readFileSync(filename, 'utf8'), { filename });
    const compiled = compileScript(descriptor, {
      id: filename, inlineTemplate: true, templateOptions: { compilerOptions: { hoistStatic: false } },
    });
    return { format: 'module-typescript', source: compiled.content, shortCircuit: true };
  },
});

type Handler = (event: object) => unknown;

/** One element, text or comment of the page. */
export class PageNode {
  tag: string;
  text = '';
  attrs: Record<string, unknown> = {};
  /** The handlers of the template and of addEventListener, in the order they were added. */
  listeners: Record<string, Handler[]> = {};
  children: PageNode[] = [];
  parent: PageNode | null = null;
  style: Record<string, string> = {};
  offsetWidth = 0;
  offsetHeight = 0;
  clientWidth = 0;
  clientHeight = 0;
  /** True for the picked entry of a list with v-model. */
  selected = false;

  /** Not a plain object, so that Vue keeps the node itself in a ref, as it does with an element. */
  readonly [Symbol.toStringTag] = 'PageNode';

  constructor(tag: string, text = '') {
    this.tag = tag;
    this.text = text;
  }

  addEventListener(type: string, handler: Handler): void {
    this.removeEventListener(type, handler);
    this.listeners[type] = [...(this.listeners[type] ?? []), handler];
  }

  removeEventListener(type: string, handler: Handler): void {
    this.listeners[type] = (this.listeners[type] ?? []).filter((one) => one !== handler);
  }

  /** False when v-show has switched off the element or one around it. */
  get isShown(): boolean {
    return this.style.display !== 'none' && (this.parent?.isShown ?? true);
  }

  getClientRects(): object[] {
    return this.isShown ? [{}] : [];
  }

  get parentElement(): PageNode | null {
    return this.parent;
  }

  get tabIndex(): number {
    const own = this.attr('tabindex');
    return own === null ? (/^(a|button|input|select|textarea)$/.test(this.tag) ? 0 : -1) : Number(own);
  }

  get disabled(): boolean {
    return this.attr('disabled') !== null;
  }

  /** The choices of a list; Vue asks for them when a v-model fills it. */
  get options(): PageNode[] {
    return this.findAll('option');
  }

  /** What v-model takes as the value of an entry; it can be an object. */
  get _value(): unknown {
    return this.attrs.value;
  }

  focus(): void {
    (document as unknown as { activeElement: PageNode }).activeElement = this;
  }

  /** The text of the element and everything in it, without extra spaces. */
  get textContent(): string {
    return [this.text, ...this.children.map((child) => child.textContent)].join(' ').replace(/\s+/g, ' ').trim();
  }

  /** The value of an attribute as the page would write it; null when it is not there. */
  attr(name: string): string | null {
    const value = this.attrs[name];
    const isSwitch = !/^(aria|data)-/.test(name);
    return value === undefined || value === null || (isSwitch && value === false) ? null : String(value);
  }

  /** True for `tag`, `#id`, `.class` and `[name="value"]`, also one after another. */
  matches(selector: string): boolean {
    const parts = selector.match(/^[\w-]+|#[\w-]+|\.[\w-]+|\[[\w-]+(?:="[^"]*")?\]/g) ?? [];
    return parts.length > 0 && parts.every((part) => {
      if (part[0] === '#') return this.attr('id') === part.slice(1);
      if (part[0] === '.') return (this.attr('class') ?? '').split(/\s+/).includes(part.slice(1));
      if (part[0] !== '[') return this.tag === part;
      const [name, value] = part.slice(1, -1).split('=');
      return value === undefined ? this.attr(name) !== null : this.attr(name) === value.slice(1, -1);
    });
  }

  findAll(selector: string): PageNode[] {
    return this.children.flatMap((child) => [...(child.matches(selector) ? [child] : []), ...child.findAll(selector)]);
  }

  /** The first match; a missing one fails the test. */
  find(selector: string): PageNode {
    const [found] = this.findAll(selector);
    if (!found) throw new Error(`${selector} is not on the page`);
    return found;
  }

  contains(other: PageNode | null): boolean {
    return other !== null && (other === this || this.contains(other.parent));
  }

  /** Several selectors, in the order of the page. */
  querySelectorAll(selectors: string): PageNode[] {
    const wanted = selectors.split(', ');
    return this.children.flatMap((child) => [
      ...(wanted.some((selector) => child.matches(selector)) ? [child] : []), ...child.querySelectorAll(selectors),
    ]);
  }

  querySelector(selectors: string): PageNode | null {
    return this.findAll(selectors)[0] ?? null;
  }

  /** The element itself or the nearest one around it that matches. */
  closest(selector: string): PageNode | null {
    return this.matches(selector) ? this : this.parent?.closest(selector) ?? null;
  }

  /** The data attributes by their names in a script. */
  get dataset(): Record<string, string> {
    const names = Object.keys(this.attrs).filter((name) => name.startsWith('data-'));
    return Object.fromEntries(names.map((name) => [name.slice(5).replace(/-(\w)/g, (_dash, letter) => letter.toUpperCase()), String(this.attrs[name])]));
  }

  get classList(): { contains: (name: string) => boolean } {
    return { contains: (name) => this.matches(`.${name}`) };
  }

  /** Everything on this page is in the top left corner and has no size. */
  getBoundingClientRect(): object {
    return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 };
  }

  get offsetParent(): PageNode | null {
    return this.isShown ? this.parent : null;
  }

  /** Send an event to the element and up through its parents; false when something prevented its default. */
  fire(type: string, fields: Record<string, unknown> = {}): boolean {
    let isStopped = false;
    let isPrevented = false;
    const event = {
      type, target: this as PageNode, currentTarget: this as PageNode, button: 0, ...fields,
      // Both return nothing, as in a browser; Vue looks at that.
      stopPropagation: () => void (isStopped = true),
      preventDefault: () => void (isPrevented = true),
    };
    for (let node: PageNode | null = this; node && !isStopped; node = node.parent) {
      event.currentTarget = node;
      for (const handler of node.listeners[type] ?? []) handler(event);
    }
    return !isPrevented;
  }
}

/** Take a node out of its parent. */
function detach(node: PageNode): void {
  if (node.parent) node.parent.children = node.parent.children.filter((child) => child !== node);
  node.parent = null;
}

/** What is teleported out of a component ends here. */
export const body = new PageNode('body');

// The window and the document take listeners; firePage sends them an event.
for (const place of [window, document]) {
  const events = new EventTarget();
  Object.assign(place, {
    addEventListener: events.addEventListener.bind(events),
    removeEventListener: events.removeEventListener.bind(events),
    dispatchEvent: events.dispatchEvent.bind(events),
  });
}
Object.assign(window, { innerWidth: 1200, innerHeight: 800 });
Object.assign(document, { activeElement: body, body });

/** The observers that watch something now. */
const resizeWatchers = new Set<PageResizeObserver>();

/** Reports only when a test says so, with fireResize. */
class PageResizeObserver {
  targets = new Set<PageNode>();
  report: () => void;

  constructor(report: () => void) {
    this.report = report;
  }

  observe(target: PageNode): void {
    this.targets.add(target);
    resizeWatchers.add(this);
  }

  unobserve(target: PageNode): void {
    this.targets.delete(target);
  }

  disconnect(): void {
    this.targets.clear();
    resizeWatchers.delete(this);
  }
}
Object.assign(globalThis, { ResizeObserver: PageResizeObserver });

/** Tell whoever watches the element that its size changed; returns how many were told. */
export function fireResize(node: PageNode): number {
  const told = [...resizeWatchers].filter((watcher) => watcher.targets.has(node));
  for (const watcher of told) watcher.report();
  return told.length;
}

/** Send an event to the window or the document. */
export function firePage(place: Window | Document, type: string, fields: Record<string, unknown> = {}): boolean {
  const event = new Event(type, { cancelable: true });
  for (const [name, value] of Object.entries(fields)) Object.defineProperty(event, name, { value });
  return place.dispatchEvent(event);
}
const { createApp } = createRenderer<PageNode, PageNode>({
  insert(child, parent, anchor) {
    detach(child);
    parent.children.splice(anchor ? parent.children.indexOf(anchor) : parent.children.length, 0, child);
    child.parent = parent;
  },
  remove: detach,
  createElement: (tag) => new PageNode(tag),
  createText: (text) => new PageNode('#text', text),
  createComment: () => new PageNode('#comment'),
  setText: (node, text) => (node.text = text),
  setElementText: (node, text) => {
    node.children = [new PageNode('#text', text)];
  },
  parentNode: (node) => node.parent,
  nextSibling: (node) => node.parent?.children[node.parent.children.indexOf(node) + 1] ?? null,
  querySelector: () => body,
  patchProp: (node, key, _before, value) => {
    const isNew = !(key in node.attrs);
    node.attrs[key] = value;
    if (!isNew || !/^on[A-Z]/.test(key)) return;
    node.addEventListener(`${key[2].toLowerCase()}${key.slice(3)}`, (event) => {
      for (const handler of [node.attrs[key]].flat() as Array<Handler | null | undefined>) handler?.(event);
    });
  },
});

/** Show the component; the node holds it, `unmount` takes it away again. */
export function mountComponent(component: Component, props: Record<string, unknown> = {}): { page: PageNode; unmount: () => void } {
  const page = new PageNode('main');
  const app = createApp(component, props);
  app.directive('select-face', {});
  app.mount(page);
  return { page, unmount: () => app.unmount() };
}
