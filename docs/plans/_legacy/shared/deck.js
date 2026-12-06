/**
 * ResonantAudio — 2-Axis Floating Island Plan Navigator & Interactive UML Engine
 * Zero-dependency, offline-first, strictly OOP architecture.
 */

class DeckConfig {
  static STORAGE_PREFIX = "resonant_plan_notes_v2_";
  static TOAST_MS = 2200;
  static MIN_ZOOM = 0.45;
  static MAX_ZOOM = 1.85;
  static ZOOM_STEP = 0.15;

  static LENS_ORDER = ["overview", "uml", "algorithms", "data", "decisions", "verification"];

  static LENS_META = {
    overview: {
      label: "Overview & Scope",
      svg: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>`,
    },
    uml: {
      label: "Interactive UML Graph",
      svg: `<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="3" width="7" height="6" rx="1.5"/><rect x="8.5" y="15" width="7" height="6" rx="1.5"/><path d="M6.5 9v3h11V9M12 12v3"/></svg>`,
    },
    algorithms: {
      label: "Algorithms & Pseudocode",
      svg: `<svg viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/><line x1="14" y1="4" x2="10" y2="20"/></svg>`,
    },
    data: {
      label: "Data, Enums & Constants",
      svg: `<svg viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 11v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/></svg>`,
    },
    decisions: {
      label: "Decisions & Technologies",
      svg: `<svg viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 12 12 17 22 12"/><polyline points="2 17 12 22 22 17"/></svg>`,
    },
    verification: {
      label: "Verification & Tests",
      svg: `<svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>`,
    },
  };

  static CHUNK_ICONS = {
    compass: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><polygon points="16 8 14 14 8 16 10 10 16 8"/></svg>`,
    package: `<svg viewBox="0 0 24 24"><path d="M16.5 9.4 7.5 4.2"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.3 7 12 12 20.7 7"/><line x1="12" y1="22" x2="12" y2="12"/></svg>`,
    cpu: `<svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 1v5M15 1v5M9 18v5M15 18v5M1 9h5M1 15h5M18 9h5M18 15h5"/></svg>`,
    server: `<svg viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="7" rx="2"/><rect x="2" y="14" width="20" height="7" rx="2"/><circle cx="6" cy="6.5" r="1"/><circle cx="6" cy="17.5" r="1"/></svg>`,
    api: `<svg viewBox="0 0 24 24"><path d="M4 12h16M14 6l6 6-6 6"/><circle cx="6" cy="12" r="2"/></svg>`,
    mic: `<svg viewBox="0 0 24 24"><rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10v1a7 7 0 0 0 14 0v-1M12 18v4M8 22h8"/></svg>`,
    plug: `<svg viewBox="0 0 24 24"><path d="M12 22v-5"/><path d="M9 8V2M15 8V2"/><path d="M18 8v5a6 6 0 0 1-12 0V8z"/></svg>`,
    ring: `<svg viewBox="0 0 24 24"><path d="M21 12a9 9 0 1 1-3-6.7"/><polyline points="21 3 21 9 15 9"/></svg>`,
    wave: `<svg viewBox="0 0 24 24"><path d="M2 12h3l2-6 4 12 3-8 2 4h6"/></svg>`,
    gauge: `<svg viewBox="0 0 24 24"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>`,
    graph: `<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="2.5"/><circle cx="19" cy="6" r="2.5"/><circle cx="19" cy="18" r="2.5"/><line x1="7.3" y1="11" x2="16.7" y2="7"/><line x1="7.3" y1="13" x2="16.7" y2="17"/></svg>`,
    sliders: `<svg viewBox="0 0 24 24"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><circle cx="4" cy="12" r="2"/><circle cx="12" cy="10" r="2"/><circle cx="20" cy="14" r="2"/></svg>`,
    spark: `<svg viewBox="0 0 24 24"><path d="M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z"/></svg>`,
    record: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4" fill="currentColor" stroke="none"/></svg>`,
    shield: `<svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>`,
  };
}

class ToastNotifier {
  constructor() {
    this._el = document.createElement("div");
    this._el.className = "deck-toast";
    document.body.appendChild(this._el);
    this._timer = null;
  }

  show(message) {
    this._el.textContent = message;
    this._el.classList.add("show");
    if (this._timer !== null) window.clearTimeout(this._timer);
    this._timer = window.setTimeout(() => this._el.classList.remove("show"), DeckConfig.TOAST_MS);
    return true;
  }
}

class PseudocodeFormatter {
  static KEYWORDS = new Set([
    "CLASS", "INTERFACE", "ABSTRACT", "ENUM", "STRUCT", "METHOD", "FUNCTION",
    "CONST", "LET", "IF", "ELIF", "ELSE", "FOR", "EACH", "IN", "WHILE",
    "TRY", "CATCH", "RETURN", "CALL", "NEW", "AND", "OR", "NOT", "TRUE",
    "FALSE", "NONE", "LOCK", "UNLOCK", "SLEEP", "REGISTER", "CONTINUE", "BREAK"
  ]);

  static TYPES = new Set([
    "int", "float", "float32", "bool", "str", "bytes", "dict", "list", "tuple",
    "Path", "ndarray", "ServiceResult", "StatusCode", "AudioNode", "NodeTelemetry",
    "AudioDeviceInfo", "VirtualCableStatus", "SpscRingBuffer", "AudioEngineConfig",
    "AudioEngineStatus", "PipelineTelemetryPacket", "GraphEdge", "CompiledExecutionPlan",
    "AuditionSelection", "PipelineBlockOutput", "HttpMethod", "ApiRoute", "ApiRouter"
  ]);

  static escapeHtml(raw) {
    return String(raw)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  static highlightLine(rawLine) {
    const regex = /(\/\/.*$|#.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)/g;
    let out = "";
    let last = 0;
    let match = null;
    while ((match = regex.exec(rawLine)) !== null) {
      if (match.index > last) out += PseudocodeFormatter.escapeHtml(rawLine.slice(last, match.index));
      const tok = match[0];
      const esc = PseudocodeFormatter.escapeHtml(tok);
      if (tok.startsWith("//") || tok.startsWith("#")) out += `<span class="tok-cmt">${esc}</span>`;
      else if (tok.startsWith("\"") || tok.startsWith("'")) out += `<span class="tok-str">${esc}</span>`;
      else if (/^\d/.test(tok)) out += `<span class="tok-num">${esc}</span>`;
      else if (PseudocodeFormatter.KEYWORDS.has(tok)) out += `<span class="tok-kw">${esc}</span>`;
      else if (PseudocodeFormatter.TYPES.has(tok)) out += `<span class="tok-type">${esc}</span>`;
      else out += esc;
      last = regex.lastIndex;
    }
    if (last < rawLine.length) out += PseudocodeFormatter.escapeHtml(rawLine.slice(last));
    return out;
  }

  static formatAll(toast) {
    const blocks = document.querySelectorAll("pre.pseudo-code");
    blocks.forEach((pre) => {
      const raw = pre.textContent.replace(/^\n+|\n+$/g, "");
      pre.dataset.rawCode = raw;
      pre.innerHTML = raw.split("\n").map((line, i) => {
        const ln = String(i + 1).padStart(2, "0");
        return `<span class="pseudo-line"><span class="pseudo-ln">${ln}</span><span class="pseudo-txt">${PseudocodeFormatter.highlightLine(line)}</span></span>`;
      }).join("");
    });

    document.querySelectorAll("[data-copy-pseudo]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const block = btn.closest(".pseudo-block");
        const pre = block ? block.querySelector("pre.pseudo-code") : null;
        if (!pre) return;
        const txt = pre.dataset.rawCode || pre.textContent;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(() => toast.show("Pseudocode copied"));
        }
      });
    });
    return blocks.length;
  }
}

class InteractiveUmlGraph {
  constructor(shellEl, spec) {
    this._shell = shellEl;
    this._spec = spec;
    this._nodes = spec.nodes.map((n) => ({
      ...n,
      origX: n.x,
      origY: n.y,
      x: n.x,
      y: n.y,
    }));
    this._edges = spec.edges || [];
    this._nodeMap = new Map(this._nodes.map((n) => [n.id, n]));
    this._cardEls = new Map();
    this._zoom = 1.0;
    this._panX = 40;
    this._panY = 60;
    this._selectedId = null;
    this._filterType = "all";
    this._hasAutoFitted = false;

    this._buildDom();
    this._renderNodes();
    this._renderEdges();
    this._bindInteractions();
  }

  _buildDom() {
    this._shell.innerHTML = `
      <div class="uml-toolbar-float">
        <button type="button" class="mini-btn active" data-uml-mode="compact">Compact</button>
        <button type="button" class="mini-btn" data-uml-mode="detailed">Detailed</button>
        <span style="width:1px;height:18px;background:var(--border);margin:0 2px;"></span>
        <button type="button" class="mini-btn active" data-uml-filter="all">All</button>
        <button type="button" class="mini-btn" data-uml-filter="inherits">Inherits</button>
        <button type="button" class="mini-btn" data-uml-filter="composes">Composes</button>
        <button type="button" class="mini-btn" data-uml-filter="uses">Uses</button>
        <span style="width:1px;height:18px;background:var(--border);margin:0 2px;"></span>
        <button type="button" class="mini-btn" data-uml-zoom="out">−</button>
        <span class="view-id-chip" data-uml-zoom-val style="padding:0 4px;">100%</span>
        <button type="button" class="mini-btn" data-uml-zoom="in">+</button>
        <button type="button" class="mini-btn" data-uml-fit>Fit</button>
        <button type="button" class="mini-btn" data-uml-reset>Reset</button>
      </div>
      <div class="uml-viewport">
        <div class="uml-world">
          <svg class="uml-edges-svg" xmlns="http://www.w3.org/2000/svg"></svg>
        </div>
      </div>
      <div class="uml-legend-float">
        <span class="uml-legend-item"><span class="uml-swatch" style="background:#38bdf8;"></span>Inherits / Implements</span>
        <span class="uml-legend-item"><span class="uml-swatch" style="background:#7c8ff8;"></span>Composes</span>
        <span class="uml-legend-item"><span class="uml-swatch" style="background:#a78bfa;"></span>Uses / Dependency</span>
        <span class="uml-legend-item"><span class="uml-swatch" style="background:#2dce89;"></span>Signal / Data Flow</span>
        <span style="color:var(--text-dim);">• Drag cards • Scroll zoom • Click class to inspect</span>
      </div>
      <aside class="uml-inspector">
        <div class="uml-insp-head">
          <div>
            <div class="uml-card-stereo" data-insp-stereo></div>
            <div class="uml-card-name" data-insp-name style="font-size:18px;"></div>
            <div style="font-family:var(--font-mono);font-size:11.5px;color:var(--text-muted);margin-top:3px;" data-insp-mod></div>
          </div>
          <button type="button" class="mini-btn" data-insp-close>✕</button>
        </div>
        <div class="uml-insp-body" data-insp-body></div>
      </aside>
    `;

    this._viewport = this._shell.querySelector(".uml-viewport");
    this._world = this._shell.querySelector(".uml-world");
    this._svg = this._shell.querySelector(".uml-edges-svg");
    this._inspector = this._shell.querySelector(".uml-inspector");
    this._zoomLabel = this._shell.querySelector("[data-uml-zoom-val]");
    return true;
  }

  _stereotypeLabel(stereo) {
    const map = {
      abstract: "<<abstract / interface>>",
      service: "<<microservice>>",
      enum: "<<enum>>",
      dto: "<<dto / data>>",
      controller: "<<controller>>",
      constants: "<<constants>>",
      phase: "<<phase>>",
    };
    return map[stereo] || `<<${stereo || "class"}>>`;
  }

  _renderNodes() {
    this._nodes.forEach((node) => {
      const card = document.createElement("div");
      card.className = `uml-node-card stereo-${node.stereotype || "service"}`;
      card.dataset.nodeId = node.id;
      card.style.left = `${node.x}px`;
      card.style.top = `${node.y}px`;

      const attrs = node.attributes || [];
      const methods = node.methods || [];
      const attrsHtml = attrs.length
        ? `<div class="uml-detail-section">${attrs.map((a) => `<div class="uml-detail-attr">${PseudocodeFormatter.escapeHtml(a)}</div>`).join("")}</div>`
        : "";
      const methodsHtml = methods.length
        ? `<div class="uml-detail-section">${methods.map((m) => `<div class="uml-detail-method">${PseudocodeFormatter.escapeHtml(m)}</div>`).join("")}</div>`
        : "";

      const countBits = [];
      if (attrs.length) countBits.push(`${attrs.length} attrs`);
      if (methods.length) countBits.push(`${methods.length} methods`);

      card.innerHTML = `
        <div class="uml-card-head">
          <div class="uml-card-stereo">${PseudocodeFormatter.escapeHtml(this._stereotypeLabel(node.stereotype))}</div>
          <div class="uml-card-name">${PseudocodeFormatter.escapeHtml(node.name)}</div>
        </div>
        <div class="uml-card-srp">${PseudocodeFormatter.escapeHtml(node.srp || "")}</div>
        <div class="uml-card-counts">
          <span>${countBits.join(" • ") || "Click to inspect"}</span>
        </div>
        <div class="uml-card-details">${attrsHtml}${methodsHtml}</div>
      `;

      this._world.appendChild(card);
      this._cardEls.set(node.id, card);
    });
    return true;
  }

  _getCardRect(node) {
    const el = this._cardEls.get(node.id);
    const w = el ? el.offsetWidth || 268 : 268;
    const h = el ? el.offsetHeight || 110 : 110;
    return { x: node.x, y: node.y, w, h, cx: node.x + w / 2, cy: node.y + h / 2 };
  }

  _computeEdgePath(srcRect, dstRect) {
    const dx = dstRect.cx - srcRect.cx;
    const dy = dstRect.cy - srcRect.cy;
    let x1, y1, x2, y2, c1x, c1y, c2x, c2y;

    if (Math.abs(dy) >= Math.abs(dx) * 0.72) {
      // Vertical docking
      if (dy >= 0) {
        x1 = srcRect.cx; y1 = srcRect.y + srcRect.h;
        x2 = dstRect.cx; y2 = dstRect.y;
        const t = Math.max(36, Math.abs(y2 - y1) * 0.45);
        c1x = x1; c1y = y1 + t; c2x = x2; c2y = y2 - t;
      } else {
        x1 = srcRect.cx; y1 = srcRect.y;
        x2 = dstRect.cx; y2 = dstRect.y + dstRect.h;
        const t = Math.max(36, Math.abs(y1 - y2) * 0.45);
        c1x = x1; c1y = y1 - t; c2x = x2; c2y = y2 + t;
      }
    } else {
      // Horizontal docking
      if (dx >= 0) {
        x1 = srcRect.x + srcRect.w; y1 = srcRect.cy;
        x2 = dstRect.x; y2 = dstRect.cy;
        const t = Math.max(36, Math.abs(x2 - x1) * 0.45);
        c1x = x1 + t; c1y = y1; c2x = x2 - t; c2y = y2;
      } else {
        x1 = srcRect.x; y1 = srcRect.cy;
        x2 = dstRect.x + dstRect.w; y2 = dstRect.cy;
        const t = Math.max(36, Math.abs(x1 - x2) * 0.45);
        c1x = x1 - t; c1y = y1; c2x = x2 + t; c2y = y2;
      }
    }

    return {
      d: `M ${x1} ${y1} C ${c1x} ${c1y}, ${c2x} ${c2y}, ${x2} ${y2}`,
      mx: (x1 + x2) / 2,
      my: (y1 + y2) / 2,
    };
  }

  _matchesFilter(edgeType) {
    if (this._filterType === "all") return true;
    if (this._filterType === "inherits") return edgeType === "inherits" || edgeType === "implements";
    return edgeType === this._filterType;
  }

  _renderEdges() {
    const uid = this._shell.dataset.umlUid || (this._shell.dataset.umlUid = Math.random().toString(36).slice(2, 7));
    const defs = `
      <defs>
        <marker id="m-inh-${uid}" viewBox="0 0 14 14" refX="13" refY="7" markerWidth="10" markerHeight="10" orient="auto">
          <path d="M 1 1 L 13 7 L 1 13 Z" fill="#080c15" stroke="#38bdf8" stroke-width="1.8" />
        </marker>
        <marker id="m-comp-${uid}" viewBox="0 0 16 12" refX="2" refY="6" markerWidth="12" markerHeight="9" orient="auto">
          <path d="M 1 6 L 8 1 L 15 6 L 8 11 Z" fill="#7c8ff8" />
        </marker>
        <marker id="m-use-${uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
          <path d="M 1 1 L 9 5 L 1 9" fill="none" stroke="#a78bfa" stroke-width="1.8" />
        </marker>
        <marker id="m-flow-${uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#2dce89" />
        </marker>
      </defs>
    `;

    let pathsHtml = "";
    this._edges.forEach((edge) => {
      if (!this._matchesFilter(edge.type)) return;
      const src = this._nodeMap.get(edge.from);
      const dst = this._nodeMap.get(edge.to);
      if (!src || !dst) return;

      const geo = this._computeEdgePath(this._getCardRect(src), this._getCardRect(dst));
      const isRelated = this._selectedId !== null && (edge.from === this._selectedId || edge.to === this._selectedId);
      const cls = [
        "uml-edge-path",
        `type-${edge.type || "uses"}`,
        this._selectedId !== null ? (isRelated ? "highlighted" : "dimmed") : "",
      ].join(" ");

      let markers = "";
      if (edge.type === "inherits" || edge.type === "implements") markers = `marker-end="url(#m-inh-${uid})"`;
      else if (edge.type === "composes") markers = `marker-start="url(#m-comp-${uid})"`;
      else if (edge.type === "flows") markers = `marker-end="url(#m-flow-${uid})"`;
      else markers = `marker-end="url(#m-use-${uid})"`;

      pathsHtml += `<path class="${cls}" d="${geo.d}" ${markers} />`;

      if (edge.label) {
        const lbl = PseudocodeFormatter.escapeHtml(edge.label);
        const w = Math.max(46, edge.label.length * 6.8 + 14);
        const lcls = this._selectedId !== null && !isRelated ? "uml-edge-label-group dimmed" : "uml-edge-label-group";
        pathsHtml += `
          <g class="${lcls}">
            <rect class="uml-edge-label-bg" x="${geo.mx - w / 2}" y="${geo.my - 10}" width="${w}" height="20" rx="6" />
            <text class="uml-edge-label-txt" x="${geo.mx}" y="${geo.my + 3.5}" text-anchor="middle">${lbl}</text>
          </g>
        `;
      }
    });

    this._svg.innerHTML = defs + pathsHtml;
    return true;
  }

  _applyTransform() {
    this._world.style.transform = `translate(${this._panX}px, ${this._panY}px) scale(${this._zoom})`;
    if (this._zoomLabel) this._zoomLabel.textContent = `${Math.round(this._zoom * 100)}%`;
    return true;
  }

  fitToView() {
    if (this._nodes.length === 0) return false;
    const vw = this._viewport.clientWidth;
    const vh = this._viewport.clientHeight;
    if (vw < 80 || vh < 80) return false;

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    this._nodes.forEach((n) => {
      const r = this._getCardRect(n);
      minX = Math.min(minX, r.x);
      minY = Math.min(minY, r.y);
      maxX = Math.max(maxX, r.x + r.w);
      maxY = Math.max(maxY, r.y + r.h);
    });

    const contentW = Math.max(200, maxX - minX);
    const contentH = Math.max(160, maxY - minY);
    const padX = 70;
    const padY = 85;
    const scaleX = (vw - padX * 2) / contentW;
    const scaleY = (vh - padY * 2) / contentH;
    this._zoom = Math.max(DeckConfig.MIN_ZOOM, Math.min(1.05, Math.min(scaleX, scaleY)));
    this._panX = (vw - contentW * this._zoom) / 2 - minX * this._zoom;
    this._panY = (vh - contentH * this._zoom) / 2 - minY * this._zoom + 8;
    this._applyTransform();
    this._renderEdges();
    this._hasAutoFitted = true;
    return true;
  }

  onBecameVisible() {
    window.requestAnimationFrame(() => {
      if (!this._hasAutoFitted) this.fitToView();
      else this._renderEdges();
    });
    return true;
  }

  selectNode(nodeId) {
    this._selectedId = nodeId;
    const neighbors = new Set();
    if (nodeId) {
      this._edges.forEach((e) => {
        if (e.from === nodeId) neighbors.add(e.to);
        if (e.to === nodeId) neighbors.add(e.from);
      });
    }

    this._cardEls.forEach((el, id) => {
      el.classList.toggle("selected", id === nodeId);
      el.classList.toggle("neighbor", nodeId !== null && id !== nodeId && neighbors.has(id));
      el.classList.toggle("dimmed", nodeId !== null && id !== nodeId && !neighbors.has(id));
    });

    this._renderEdges();
    if (nodeId) this._openInspector(nodeId);
    else this._inspector.classList.remove("open");
    return true;
  }

  _openInspector(nodeId) {
    const node = this._nodeMap.get(nodeId);
    if (!node) return false;

    this._inspector.querySelector("[data-insp-stereo]").textContent = this._stereotypeLabel(node.stereotype);
    this._inspector.querySelector("[data-insp-name]").textContent = node.name;
    this._inspector.querySelector("[data-insp-mod]").textContent = node.module || "";

    const body = this._inspector.querySelector("[data-insp-body]");
    const attrs = node.attributes || [];
    const methods = node.methods || [];
    const rels = this._edges.filter((e) => e.from === nodeId || e.to === nodeId);

    let html = `
      <div>
        <div class="uml-insp-sec-title">Single Responsibility (SRP)</div>
        <div style="font-size:13.8px;color:var(--text-secondary);line-height:1.55;">${PseudocodeFormatter.escapeHtml(node.srp || "Core architectural unit.")}</div>
      </div>
    `;

    if (node.rustEquivalent) {
      html += `
        <div>
          <div class="uml-insp-sec-title">1:1 Rust Parity</div>
          <div><code>${PseudocodeFormatter.escapeHtml(node.rustEquivalent)}</code></div>
        </div>
      `;
    }

    if (attrs.length) {
      html += `
        <div>
          <div class="uml-insp-sec-title">Attributes / Members (${attrs.length})</div>
          <div class="uml-insp-code-list">
            ${attrs.map((a) => `<div style="color:#fbbf24;">${PseudocodeFormatter.escapeHtml(a)}</div>`).join("")}
          </div>
        </div>
      `;
    }

    if (methods.length) {
      html += `
        <div>
          <div class="uml-insp-sec-title">Methods &amp; Explicit Return Types (${methods.length})</div>
          <div class="uml-insp-code-list">
            ${methods.map((m) => `<div style="color:#a7f3d0;">${PseudocodeFormatter.escapeHtml(m)}</div>`).join("")}
          </div>
        </div>
      `;
    }

    if (rels.length) {
      html += `
        <div>
          <div class="uml-insp-sec-title">Connected Classes (${rels.length})</div>
          <div class="uml-insp-pill-row">
            ${rels.map((e) => {
              const otherId = e.from === nodeId ? e.to : e.from;
              const other = this._nodeMap.get(otherId);
              if (!other) return "";
              const dir = e.from === nodeId ? `→ ${e.type}` : `← ${e.type}`;
              return `<button type="button" class="uml-rel-jump" data-jump-node="${PseudocodeFormatter.escapeHtml(otherId)}">${PseudocodeFormatter.escapeHtml(dir)}: ${PseudocodeFormatter.escapeHtml(other.name)}</button>`;
            }).join("")}
          </div>
        </div>
      `;
    }

    body.innerHTML = html;
    body.querySelectorAll("[data-jump-node]").forEach((btn) => {
      btn.addEventListener("click", () => this.selectNode(btn.dataset.jumpNode));
    });
    this._inspector.classList.add("open");
    return true;
  }

  _bindInteractions() {
    // Toolbar Mode (Compact / Detailed)
    this._shell.querySelectorAll("[data-uml-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const isDet = btn.dataset.umlMode === "detailed";
        this._shell.classList.toggle("detailed-mode", isDet);
        this._shell.querySelectorAll("[data-uml-mode]").forEach((b) => b.classList.toggle("active", b === btn));
        window.requestAnimationFrame(() => this._renderEdges());
      });
    });

    // Edge filter chips
    this._shell.querySelectorAll("[data-uml-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._filterType = btn.dataset.umlFilter;
        this._shell.querySelectorAll("[data-uml-filter]").forEach((b) => b.classList.toggle("active", b === btn));
        this._renderEdges();
      });
    });

    // Zoom / Fit / Reset
    this._shell.querySelector('[data-uml-zoom="in"]').addEventListener("click", () => this._setZoom(this._zoom + DeckConfig.ZOOM_STEP));
    this._shell.querySelector('[data-uml-zoom="out"]').addEventListener("click", () => this._setZoom(this._zoom - DeckConfig.ZOOM_STEP));
    this._shell.querySelector("[data-uml-fit]").addEventListener("click", () => this.fitToView());
    this._shell.querySelector("[data-uml-reset]").addEventListener("click", () => {
      this._nodes.forEach((n) => {
        n.x = n.origX;
        n.y = n.origY;
        const el = this._cardEls.get(n.id);
        if (el) { el.style.left = `${n.x}px`; el.style.top = `${n.y}px`; }
      });
      this.selectNode(null);
      this.fitToView();
    });

    this._inspector.querySelector("[data-insp-close]").addEventListener("click", () => this.selectNode(null));

    // Wheel zoom
    this._viewport.addEventListener("wheel", (e) => {
      e.preventDefault();
      const delta = e.deltaY < 0 ? DeckConfig.ZOOM_STEP * 0.7 : -DeckConfig.ZOOM_STEP * 0.7;
      this._setZoom(this._zoom + delta);
    }, { passive: false });

    // Background panning
    let isPanning = false;
    let panStartX = 0, panStartY = 0, panOrigX = 0, panOrigY = 0, panMoved = false;

    this._viewport.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".uml-node-card")) return;
      isPanning = true;
      panMoved = false;
      panStartX = e.clientX;
      panStartY = e.clientY;
      panOrigX = this._panX;
      panOrigY = this._panY;
      this._viewport.classList.add("panning");
    });

    window.addEventListener("pointermove", (e) => {
      if (!isPanning) return;
      const dx = e.clientX - panStartX;
      const dy = e.clientY - panStartY;
      if (Math.hypot(dx, dy) > 4) panMoved = true;
      this._panX = panOrigX + dx;
      this._panY = panOrigY + dy;
      this._applyTransform();
    });

    window.addEventListener("pointerup", () => {
      if (!isPanning) return;
      isPanning = false;
      this._viewport.classList.remove("panning");
      if (!panMoved) this.selectNode(null);
    });

    // Node card dragging + click selection
    this._cardEls.forEach((card, id) => {
      let dragging = false;
      let startX = 0, startY = 0, origX = 0, origY = 0, moved = false;

      card.addEventListener("pointerdown", (e) => {
        e.stopPropagation();
        dragging = true;
        moved = false;
        const node = this._nodeMap.get(id);
        startX = e.clientX;
        startY = e.clientY;
        origX = node.x;
        origY = node.y;
        card.setPointerCapture(e.pointerId);
      });

      card.addEventListener("pointermove", (e) => {
        if (!dragging) return;
        const dx = (e.clientX - startX) / this._zoom;
        const dy = (e.clientY - startY) / this._zoom;
        if (Math.hypot(dx, dy) > 4) moved = true;
        const node = this._nodeMap.get(id);
        node.x = Math.round(origX + dx);
        node.y = Math.round(origY + dy);
        card.style.left = `${node.x}px`;
        card.style.top = `${node.y}px`;
        this._renderEdges();
      });

      card.addEventListener("pointerup", (e) => {
        if (!dragging) return;
        dragging = false;
        try { card.releasePointerCapture(e.pointerId); } catch (_err) {}
        if (!moved) {
          this.selectNode(this._selectedId === id ? null : id);
        }
      });
    });

    return true;
  }

  _setZoom(next) {
    this._zoom = Math.max(DeckConfig.MIN_ZOOM, Math.min(DeckConfig.MAX_ZOOM, Number(next.toFixed(2))));
    this._applyTransform();
    return this._zoom;
  }
}

class ReviewNotebook {
  constructor(deckId, deckTitle, onJumpView, onNotesChanged, toast) {
    this._storageKey = `${DeckConfig.STORAGE_PREFIX}${deckId}`;
    this._deckTitle = deckTitle;
    this._onJumpView = onJumpView;
    this._onNotesChanged = onNotesChanged;
    this._toast = toast;
    this._notes = this._load();
    this._tab = "current";
    this._activeMeta = null;

    this._drawer = document.getElementById("notes-drawer");
    this._targetEl = document.getElementById("notes-target");
    this._categoryEl = document.getElementById("notes-category");
    this._textEl = document.getElementById("notes-textarea");
    this._listEl = document.getElementById("notes-list");
    this._tabCurrent = document.getElementById("notes-tab-current");
    this._tabAll = document.getElementById("notes-tab-all");
    this._countDot = document.getElementById("notes-count-dot");
    this._toggleBtn = document.getElementById("btn-notes-toggle");

    this._bind();
    this.render();
  }

  _load() {
    try {
      const raw = window.localStorage.getItem(this._storageKey);
      return raw ? JSON.parse(raw) : [];
    } catch (_err) {
      return [];
    }
  }

  _save() {
    try {
      window.localStorage.setItem(this._storageKey, JSON.stringify(this._notes));
      return true;
    } catch (_err) {
      return false;
    }
  }

  _bind() {
    if (!this._drawer) return false;
    document.getElementById("notes-add-btn").addEventListener("click", () => this.addNote());
    document.getElementById("notes-close-btn").addEventListener("click", () => this.toggle(false));
    document.getElementById("notes-copy-btn").addEventListener("click", () => this.copyMarkdown());
    document.getElementById("notes-clear-btn").addEventListener("click", () => {
      this._notes = [];
      this._save();
      this.render();
      this._onNotesChanged();
      this._toast.show("Cleared all review notes");
    });

    this._textEl.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        this.addNote();
      }
    });

    this._tabCurrent.addEventListener("click", () => {
      this._tab = "current";
      this._tabCurrent.classList.add("active");
      this._tabAll.classList.remove("active");
      this.render();
    });
    this._tabAll.addEventListener("click", () => {
      this._tab = "all";
      this._tabAll.classList.add("active");
      this._tabCurrent.classList.remove("active");
      this.render();
    });
    return true;
  }

  toggle(forceState) {
    if (!this._drawer) return false;
    const isOpen = this._drawer.classList.contains("open");
    const next = typeof forceState === "boolean" ? forceState : !isOpen;
    this._drawer.classList.toggle("open", next);
    if (this._toggleBtn) this._toggleBtn.classList.toggle("active", next);
    return next;
  }

  setTarget(meta) {
    this._activeMeta = meta;
    if (this._targetEl && meta) {
      this._targetEl.textContent = `[${meta.viewId}] ${meta.chunkLabel} • ${meta.lensLabel}`;
    }
    this.render();
    return true;
  }

  countForChunk(chunkId) {
    return this._notes.filter((n) => n.chunkId === chunkId).length;
  }

  countForView(chunkId, lens) {
    return this._notes.filter((n) => n.chunkId === chunkId && n.lens === lens).length;
  }

  addNote() {
    if (!this._activeMeta) return false;
    const body = this._textEl.value.trim();
    if (!body) {
      this._toast.show("Write a note first");
      return false;
    }
    this._notes.push({
      id: `${Date.now()}_${Math.random().toString(16).slice(2, 6)}`,
      viewId: this._activeMeta.viewId,
      chunkId: this._activeMeta.chunkId,
      chunkLabel: this._activeMeta.chunkLabel,
      lens: this._activeMeta.lens,
      lensLabel: this._activeMeta.lensLabel,
      category: this._categoryEl.value,
      body,
    });
    this._save();
    this._textEl.value = "";
    this.render();
    this._onNotesChanged();
    this._toast.show(`Saved note on ${this._activeMeta.viewId}`);
    return true;
  }

  deleteNote(id) {
    this._notes = this._notes.filter((n) => n.id !== id);
    this._save();
    this.render();
    this._onNotesChanged();
    return true;
  }

  copyMarkdown() {
    const lines = [`## Plan Review Feedback — ${this._deckTitle}`, ""];
    if (this._notes.length === 0) lines.push("No issues flagged.");
    this._notes.forEach((n) => {
      lines.push(`- **[${n.viewId} | ${n.chunkLabel} → ${n.lensLabel}] (${n.category})**: ${n.body}`);
    });
    const md = lines.join("\n");
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(md).then(() => this._toast.show("Copied review Markdown"));
    } else {
      window.prompt("Copy review feedback:", md);
    }
    return true;
  }

  render() {
    if (!this._listEl) return false;
    const total = this._notes.length;
    if (this._countDot) {
      this._countDot.textContent = String(total);
      this._countDot.classList.toggle("empty", total === 0);
    }

    const curId = this._activeMeta ? this._activeMeta.viewId : "";
    const curNotes = this._notes.filter((n) => n.viewId === curId);
    this._tabCurrent.textContent = `This View (${curNotes.length})`;
    this._tabAll.textContent = `All Notes (${total})`;

    const items = this._tab === "current" ? curNotes : this._notes;
    if (items.length === 0) {
      this._listEl.innerHTML = `<div class="callout info" style="font-size:13px;">No notes on <strong>${PseudocodeFormatter.escapeHtml(curId || "this view")}</strong> yet. Flag changes per section and copy as Markdown.</div>`;
      return true;
    }

    this._listEl.innerHTML = "";
    items.forEach((n) => {
      const card = document.createElement("div");
      card.className = "note-card";
      card.innerHTML = `
        <div class="note-card-top">
          <button type="button" class="note-jump">${PseudocodeFormatter.escapeHtml(n.viewId)}</button>
          <span class="note-tag">${PseudocodeFormatter.escapeHtml(n.category)}</span>
          <button type="button" class="note-del" title="Remove">✕</button>
        </div>
        <div class="note-body">${PseudocodeFormatter.escapeHtml(n.body)}</div>
      `;
      card.querySelector(".note-jump").addEventListener("click", () => this._onJumpView(n.chunkId, n.lens));
      card.querySelector(".note-del").addEventListener("click", () => this.deleteNote(n.id));
      this._listEl.appendChild(card);
    });
    return true;
  }
}

class TwoAxisPlanController {
  constructor() {
    this._deckId = document.body.dataset.deckId || "plan";
    this._deckTitle = document.body.dataset.deckTitle || document.title;
    this._toast = new ToastNotifier();
    this._umlGraphs = new Map();

    this._chunks = Array.from(document.querySelectorAll("section.chunk-group")).map((el) => {
      const views = {};
      el.querySelectorAll("article.lens-view").forEach((v) => {
        views[v.dataset.lens] = v;
      });
      return {
        id: el.dataset.chunkId,
        code: el.dataset.code || "",
        label: el.dataset.label || el.dataset.chunkId,
        icon: el.dataset.icon || "package",
        status: el.dataset.status || "planned",
        el,
        views,
      };
    });

    this._activeChunkIdx = 0;
    this._activeLens = "overview";

    this._leftIsland = document.getElementById("left-island");
    this._leftList = document.getElementById("left-island-list");
    this._topIsland = document.getElementById("top-island");
    this._viewIdChip = document.getElementById("corner-view-id");

    PseudocodeFormatter.formatAll(this._toast);
    this._initUmlGraphs();
    this._notebook = new ReviewNotebook(
      this._deckId,
      this._deckTitle,
      (chunkId, lens) => this.selectById(chunkId, lens),
      () => this._refreshNoteIndicators(),
      this._toast
    );
    this._buildLeftIsland();
    this._buildTopIsland();
    this._bindEvents();
    this._restoreFromHash();
  }

  _initUmlGraphs() {
    document.querySelectorAll(".uml-interactive-shell").forEach((shell) => {
      const specTag = shell.querySelector("script.uml-spec");
      if (!specTag) return;
      try {
        const spec = JSON.parse(specTag.textContent);
        const graph = new InteractiveUmlGraph(shell, spec);
        const parentView = shell.closest("article.lens-view");
        const parentChunk = shell.closest("section.chunk-group");
        if (parentChunk && parentView) {
          this._umlGraphs.set(`${parentChunk.dataset.chunkId}:${parentView.dataset.lens}`, graph);
        }
      } catch (err) {
        shell.innerHTML = `<div class="callout review" style="margin:20px;">UML JSON spec parse error: ${PseudocodeFormatter.escapeHtml(err.message)}</div>`;
      }
    });
    return true;
  }

  _buildLeftIsland() {
    this._leftList.innerHTML = "";
    this._chunks.forEach((chunk, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "left-island-item";
      btn.dataset.chunkIdx = String(idx);
      btn.dataset.chunkId = chunk.id;
      btn.dataset.tooltip = `${chunk.code ? chunk.code + " · " : ""}${chunk.label}`;
      const iconSvg = DeckConfig.CHUNK_ICONS[chunk.icon] || DeckConfig.CHUNK_ICONS.package;
      btn.innerHTML = `
        <span class="left-item-icon">${iconSvg}<span class="status-dot ${chunk.status}"></span></span>
        <span class="left-item-text">
          <span class="left-item-code">${PseudocodeFormatter.escapeHtml(chunk.code)}</span>
          <span class="left-item-label">${PseudocodeFormatter.escapeHtml(chunk.label)}</span>
        </span>
        <span class="left-item-note-pip">0</span>
      `;
      btn.addEventListener("click", () => this.selectChunk(idx));
      this._leftList.appendChild(btn);
    });
    return true;
  }

  _buildTopIsland() {
    this._topIsland.innerHTML = "";
    DeckConfig.LENS_ORDER.forEach((lensKey) => {
      const meta = DeckConfig.LENS_META[lensKey];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "top-island-btn";
      btn.dataset.lens = lensKey;
      btn.dataset.tooltip = meta.label;
      btn.setAttribute("aria-label", meta.label);
      btn.innerHTML = `${meta.svg}<span class="lens-note-dot"></span>`;
      btn.addEventListener("click", () => {
        if (!btn.classList.contains("disabled")) this.selectLens(lensKey);
      });
      this._topIsland.appendChild(btn);
    });
    return true;
  }

  _bindEvents() {
    const expandBtn = document.getElementById("left-island-toggle");
    if (expandBtn) {
      expandBtn.addEventListener("click", () => {
        const exp = this._leftIsland.classList.toggle("expanded");
        document.body.classList.toggle("left-expanded", exp);
      });
    }

    const notesBtn = document.getElementById("btn-notes-toggle");
    if (notesBtn) notesBtn.addEventListener("click", () => this._notebook.toggle());

    const copyBtn = document.getElementById("btn-copy-view-id");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const chunk = this._chunks[this._activeChunkIdx];
        const viewEl = chunk.views[this._activeLens];
        const vid = (viewEl && viewEl.dataset.viewId) || `${chunk.id}-${this._activeLens}`;
        const txt = `[${vid} | ${chunk.label} → ${DeckConfig.LENS_META[this._activeLens].label}]`;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(() => this._toast.show(`Copied ${vid}`));
        }
      });
    }

    window.addEventListener("hashchange", () => this._restoreFromHash());

    document.addEventListener("keydown", (e) => {
      const tag = document.activeElement ? document.activeElement.tagName : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        this.selectChunk(Math.min(this._chunks.length - 1, this._activeChunkIdx + 1));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        this.selectChunk(Math.max(0, this._activeChunkIdx - 1));
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        this._stepLens(1);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        this._stepLens(-1);
      } else if (e.key.toLowerCase() === "n") {
        e.preventDefault();
        this._notebook.toggle();
      } else if (e.key.toLowerCase() === "e") {
        e.preventDefault();
        const exp = this._leftIsland.classList.toggle("expanded");
        document.body.classList.toggle("left-expanded", exp);
      }
    });
    return true;
  }

  _stepLens(dir) {
    const chunk = this._chunks[this._activeChunkIdx];
    const available = DeckConfig.LENS_ORDER.filter((l) => Boolean(chunk.views[l]));
    const cur = available.indexOf(this._activeLens);
    const nextIdx = cur + dir;
    if (nextIdx >= 0 && nextIdx < available.length) {
      return this.selectLens(available[nextIdx]);
    }
    return false;
  }

  _restoreFromHash() {
    const hash = window.location.hash.replace(/^#/, "").trim();
    if (hash) {
      const [cid, lens] = hash.split("/");
      const foundIdx = this._chunks.findIndex((c) => c.id.toLowerCase() === cid.toLowerCase());
      if (foundIdx >= 0) {
        return this.selectChunk(foundIdx, lens || null, false);
      }
    }
    return this.selectChunk(0, "overview", false);
  }

  selectById(chunkId, lens) {
    const idx = this._chunks.findIndex((c) => c.id === chunkId);
    if (idx < 0) return false;
    return this.selectChunk(idx, lens);
  }

  selectChunk(idx, preferredLens = null, updateHash = true) {
    if (idx < 0 || idx >= this._chunks.length) return false;
    this._activeChunkIdx = idx;
    const chunk = this._chunks[idx];
    const targetLens = preferredLens && chunk.views[preferredLens]
      ? preferredLens
      : (chunk.views[this._activeLens] ? this._activeLens : Object.keys(chunk.views)[0]);
    return this.selectLens(targetLens, updateHash);
  }

  selectLens(lensKey, updateHash = true) {
    const chunk = this._chunks[this._activeChunkIdx];
    if (!chunk || !chunk.views[lensKey]) return false;
    this._activeLens = lensKey;

    this._chunks.forEach((c, i) => {
      c.el.classList.toggle("active", i === this._activeChunkIdx);
      Object.entries(c.views).forEach(([k, v]) => {
        v.classList.toggle("active", i === this._activeChunkIdx && k === lensKey);
      });
    });

    this._leftList.querySelectorAll(".left-island-item").forEach((btn, i) => {
      btn.classList.toggle("active", i === this._activeChunkIdx);
    });

    this._topIsland.querySelectorAll(".top-island-btn").forEach((btn) => {
      const k = btn.dataset.lens;
      btn.classList.toggle("disabled", !chunk.views[k]);
      btn.classList.toggle("active", k === lensKey);
    });

    const viewEl = chunk.views[lensKey];
    const viewId = viewEl.dataset.viewId || `${chunk.id.toUpperCase()}-${lensKey.toUpperCase()}`;
    if (this._viewIdChip) this._viewIdChip.textContent = viewId;

    this._notebook.setTarget({
      viewId,
      chunkId: chunk.id,
      chunkLabel: chunk.label,
      lens: lensKey,
      lensLabel: DeckConfig.LENS_META[lensKey].label,
    });
    this._refreshNoteIndicators();

    window.scrollTo({ top: 0, behavior: "instant" });

    const uml = this._umlGraphs.get(`${chunk.id}:${lensKey}`);
    if (uml) uml.onBecameVisible();

    if (updateHash) {
      const nextHash = `#${chunk.id}/${lensKey}`;
      try { window.history.replaceState(null, "", nextHash); } catch (_err) { window.location.hash = nextHash; }
    }
    return true;
  }

  _refreshNoteIndicators() {
    this._leftList.querySelectorAll(".left-island-item").forEach((btn) => {
      const cid = btn.dataset.chunkId;
      const count = this._notebook.countForChunk(cid);
      btn.classList.toggle("has-notes", count > 0);
      const pip = btn.querySelector(".left-item-note-pip");
      if (pip) pip.textContent = String(count);
    });

    const chunk = this._chunks[this._activeChunkIdx];
    if (chunk) {
      this._topIsland.querySelectorAll(".top-island-btn").forEach((btn) => {
        const c = this._notebook.countForView(chunk.id, btn.dataset.lens);
        btn.classList.toggle("has-notes", c > 0);
      });
    }
    return true;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (document.body.classList.contains("island-body")) {
    window.resonantPlan = new TwoAxisPlanController();
  }
});
