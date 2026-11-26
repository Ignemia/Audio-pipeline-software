/**
 * ResonantAudio — Slide-Based Architecture & Plan Presentation Engine
 * Strictly OOP, zero-dependency, offline-first presentation controller.
 */

class DeckConstants {
  static STORAGE_PREFIX = "resonant_plan_notes_v1_";
  static TOAST_DURATION_MS = 2200;
  static MIN_ZOOM = 0.5;
  static MAX_ZOOM = 2.6;
  static ZOOM_STEP = 0.2;
}

class ToastNotifier {
  constructor() {
    this._element = document.createElement("div");
    this._element.className = "deck-toast";
    document.body.appendChild(this._element);
    this._timerId = null;
  }

  show(message) {
    this._element.textContent = message;
    this._element.classList.add("show");
    if (this._timerId !== null) {
      window.clearTimeout(this._timerId);
    }
    this._timerId = window.setTimeout(() => {
      this._element.classList.remove("show");
    }, DeckConstants.TOAST_DURATION_MS);
    return true;
  }
}

class PseudocodeHighlighter {
  static KEYWORDS = new Set([
    "CLASS", "INTERFACE", "ABSTRACT", "ENUM", "STRUCT", "METHOD", "FUNCTION",
    "CONSTRUCTOR", "CONST", "LET", "VAR", "IF", "ELIF", "ELSE", "THEN",
    "FOR", "EACH", "IN", "WHILE", "LOOP", "SWITCH", "CASE", "DEFAULT",
    "TRY", "CATCH", "FINALLY", "RAISE", "THROW", "RETURN", "YIELD",
    "CALL", "NEW", "AND", "OR", "NOT", "TRUE", "FALSE", "NULL", "NONE",
    "LOCK", "UNLOCK", "ATOMIC", "EMIT", "ASSERT", "MATCH", "AWAIT", "BREAK", "CONTINUE"
  ]);

  static TYPES = new Set([
    "int", "float", "float32", "bool", "str", "bytes", "dict", "list", "tuple",
    "Path", "ndarray", "ServiceResult", "StatusCode", "AudioNode", "NodeTelemetry",
    "NodeConfigMode", "PackageStatus", "PackageInfoBase", "HttpServerStatus",
    "StaticAssetService", "HttpControlServerService", "AppLaunchOptions",
    "HttpMethod", "ApiRoute", "ApiRouter", "PipelineStateStoreService", "Optional"
  ]);

  static escapeHtml(raw) {
    return raw
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  static highlightLine(rawLine) {
    // Single-pass tokenizer: comments, strings, numbers, identifiers
    const tokenRegex = /(\/\/.*$|#.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)/g;
    let result = "";
    let lastIndex = 0;
    let match = null;

    while ((match = tokenRegex.exec(rawLine)) !== null) {
      if (match.index > lastIndex) {
        result += PseudocodeHighlighter.escapeHtml(rawLine.slice(lastIndex, match.index));
      }
      const token = match[0];
      const escaped = PseudocodeHighlighter.escapeHtml(token);

      if (token.startsWith("//") || token.startsWith("#")) {
        result += `<span class="tok-cmt">${escaped}</span>`;
      } else if (token.startsWith("\"") || token.startsWith("'")) {
        result += `<span class="tok-str">${escaped}</span>`;
      } else if (/^\d/.test(token)) {
        result += `<span class="tok-num">${escaped}</span>`;
      } else if (PseudocodeHighlighter.KEYWORDS.has(token)) {
        result += `<span class="tok-kw">${escaped}</span>`;
      } else if (PseudocodeHighlighter.TYPES.has(token)) {
        result += `<span class="tok-type">${escaped}</span>`;
      } else {
        result += escaped;
      }
      lastIndex = tokenRegex.lastIndex;
    }

    if (lastIndex < rawLine.length) {
      result += PseudocodeHighlighter.escapeHtml(rawLine.slice(lastIndex));
    }
    return result;
  }

  static formatAll(toast) {
    const blocks = document.querySelectorAll("pre.pseudo-code");
    blocks.forEach((pre) => {
      const rawText = pre.textContent.replace(/^\n+|\n+$/g, "");
      pre.dataset.rawCode = rawText;
      const lines = rawText.split("\n");
      const htmlLines = lines.map((line, idx) => {
        const lineNum = String(idx + 1).padStart(2, "0");
        return `<span class="pseudo-line"><span class="pseudo-ln">${lineNum}</span><span class="pseudo-txt">${PseudocodeHighlighter.highlightLine(line)}</span></span>`;
      });
      pre.innerHTML = htmlLines.join("");
    });

    document.querySelectorAll("[data-copy-pseudo]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const container = btn.closest(".pseudo-block");
        const pre = container ? container.querySelector("pre.pseudo-code") : null;
        if (!pre) return;
        const text = pre.dataset.rawCode || pre.textContent;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(() => toast.show("Pseudocode copied to clipboard"));
        } else {
          toast.show("Clipboard unavailable in this context");
        }
      });
    });
    return blocks.length;
  }
}

class DiagramLightbox {
  constructor() {
    this._zoom = 1.0;
    this._backdrop = this._createModal();
    this._stageContent = this._backdrop.querySelector(".lightbox-content");
    this._titleEl = this._backdrop.querySelector(".lightbox-title");
    this._zoomLabel = this._backdrop.querySelector(".lightbox-zoom-label");
    this._bindEvents();
  }

  _createModal() {
    const modal = document.createElement("div");
    modal.className = "modal-backdrop";
    modal.id = "diagram-lightbox";
    modal.innerHTML = `
      <div class="modal-bar">
        <h2 class="lightbox-title">Diagram Inspector</h2>
        <div style="display:flex;align-items:center;gap:8px;">
          <button type="button" class="deck-btn" data-lb-zoom="out">− Zoom Out</button>
          <span class="slide-counter lightbox-zoom-label">100%</span>
          <button type="button" class="deck-btn" data-lb-zoom="in">+ Zoom In</button>
          <button type="button" class="deck-btn" data-lb-zoom="reset">Reset</button>
          <button type="button" class="deck-btn primary" data-lb-close>✕ Close (Esc)</button>
        </div>
      </div>
      <div class="lightbox-stage">
        <div class="lightbox-content"></div>
      </div>
    `;
    document.body.appendChild(modal);
    return modal;
  }

  _bindEvents() {
    this._backdrop.querySelector("[data-lb-close]").addEventListener("click", () => this.close());
    this._backdrop.querySelector('[data-lb-zoom="in"]').addEventListener("click", () => this.adjustZoom(DeckConstants.ZOOM_STEP));
    this._backdrop.querySelector('[data-lb-zoom="out"]').addEventListener("click", () => this.adjustZoom(-DeckConstants.ZOOM_STEP));
    this._backdrop.querySelector('[data-lb-zoom="reset"]').addEventListener("click", () => this.setZoom(1.0));
    this._backdrop.addEventListener("click", (e) => {
      if (e.target === this._backdrop) this.close();
    });

    document.querySelectorAll(".uml-frame").forEach((frame) => {
      const expandBtn = frame.querySelector("[data-expand-diagram]");
      const titleNode = frame.querySelector(".uml-toolbar-title");
      const svgNode = frame.querySelector(".uml-canvas svg");
      if (expandBtn && svgNode) {
        expandBtn.addEventListener("click", () => {
          const title = titleNode ? titleNode.textContent.trim() : "Diagram Inspector";
          this.open(svgNode, title);
        });
      }
    });
    return true;
  }

  open(svgNode, title) {
    this._titleEl.textContent = title;
    this._stageContent.innerHTML = "";
    const clone = svgNode.cloneNode(true);
    clone.style.maxWidth = "none";
    clone.style.minWidth = "960px";
    this._stageContent.appendChild(clone);
    this.setZoom(1.0);
    this._backdrop.classList.add("open");
    return true;
  }

  close() {
    this._backdrop.classList.remove("open");
    return true;
  }

  isOpen() {
    return this._backdrop.classList.contains("open");
  }

  adjustZoom(delta) {
    return this.setZoom(this._zoom + delta);
  }

  setZoom(nextZoom) {
    this._zoom = Math.max(DeckConstants.MIN_ZOOM, Math.min(DeckConstants.MAX_ZOOM, Number(nextZoom.toFixed(2))));
    this._stageContent.style.transform = `scale(${this._zoom})`;
    this._zoomLabel.textContent = `${Math.round(this._zoom * 100)}%`;
    return this._zoom;
  }
}

class SlideReviewNotebook {
  constructor(deckId, deckTitle, onSelectSlide, onNotesChanged, toast) {
    this._deckId = deckId;
    this._deckTitle = deckTitle;
    this._storageKey = `${DeckConstants.STORAGE_PREFIX}${deckId}`;
    this._onSelectSlide = onSelectSlide;
    this._onNotesChanged = onNotesChanged;
    this._toast = toast;
    this._notes = this._loadNotes();
    this._activeTab = "current";
    this._currentSlide = null;

    this._drawer = document.getElementById("notes-drawer");
    this._targetLabel = document.getElementById("notes-slide-target");
    this._categorySelect = document.getElementById("notes-category");
    this._textarea = document.getElementById("notes-textarea");
    this._addBtn = document.getElementById("notes-add-btn");
    this._listEl = document.getElementById("notes-list");
    this._tabCurrent = document.getElementById("notes-tab-current");
    this._tabAll = document.getElementById("notes-tab-all");
    this._copyBtn = document.getElementById("notes-copy-btn");
    this._clearBtn = document.getElementById("notes-clear-btn");
    this._countBadge = document.getElementById("notes-count-badge");

    this._bindEvents();
    this.render();
  }

  _loadNotes() {
    try {
      const raw = window.localStorage.getItem(this._storageKey);
      return raw ? JSON.parse(raw) : [];
    } catch (_err) {
      return [];
    }
  }

  _saveNotes() {
    try {
      window.localStorage.setItem(this._storageKey, JSON.stringify(this._notes));
      return true;
    } catch (_err) {
      return false;
    }
  }

  _bindEvents() {
    if (!this._drawer) return false;

    this._addBtn.addEventListener("click", () => this.addNoteFromForm());
    this._textarea.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        this.addNoteFromForm();
      }
    });

    this._tabCurrent.addEventListener("click", () => {
      this._activeTab = "current";
      this._tabCurrent.classList.add("active");
      this._tabAll.classList.remove("active");
      this.render();
    });

    this._tabAll.addEventListener("click", () => {
      this._activeTab = "all";
      this._tabAll.classList.add("active");
      this._tabCurrent.classList.remove("active");
      this.render();
    });

    this._copyBtn.addEventListener("click", () => this.copyMarkdownSummary());
    this._clearBtn.addEventListener("click", () => {
      if (this._notes.length === 0) return;
      this._notes = [];
      this._saveNotes();
      this.render();
      this._onNotesChanged();
      this._toast.show("Cleared all slide review notes");
    });

    const closeBtn = document.getElementById("notes-close-btn");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => this.toggle(false));
    }
    return true;
  }

  setCurrentSlide(slideMeta) {
    this._currentSlide = slideMeta;
    if (this._targetLabel && slideMeta) {
      this._targetLabel.textContent = `Target: [${slideMeta.id}] ${slideMeta.title}`;
    }
    this.render();
    return true;
  }

  toggle(forceState) {
    if (!this._drawer) return false;
    const isCurrentlyOpen = !this._drawer.classList.contains("collapsed");
    const nextOpen = typeof forceState === "boolean" ? forceState : !isCurrentlyOpen;
    this._drawer.classList.toggle("collapsed", !nextOpen);
    const toggleBtn = document.getElementById("btn-toggle-notes");
    if (toggleBtn) toggleBtn.classList.toggle("active", nextOpen);
    return nextOpen;
  }

  getCountForSlide(slideId) {
    return this._notes.filter((n) => n.slideId === slideId).length;
  }

  addNoteFromForm() {
    if (!this._currentSlide) return false;
    const text = this._textarea.value.trim();
    if (!text) {
      this._toast.show("Enter a review note before adding");
      return false;
    }

    const note = {
      id: `${Date.now()}_${Math.random().toString(16).slice(2, 6)}`,
      slideId: this._currentSlide.id,
      slideTitle: this._currentSlide.title,
      category: this._categorySelect.value,
      body: text,
      createdAt: new Date().toISOString(),
    };
    this._notes.push(note);
    this._saveNotes();
    this._textarea.value = "";
    this.render();
    this._onNotesChanged();
    this._toast.show(`Logged note on Slide ${note.slideId}`);
    return true;
  }

  deleteNote(noteId) {
    this._notes = this._notes.filter((n) => n.id !== noteId);
    this._saveNotes();
    this.render();
    this._onNotesChanged();
    return true;
  }

  buildMarkdownSummary() {
    if (this._notes.length === 0) {
      return `## Slide Review Feedback — ${this._deckTitle}\n\nNo issues flagged.`;
    }
    const lines = [`## Slide Review Feedback — ${this._deckTitle}`, ""];
    this._notes.forEach((n) => {
      lines.push(`- **[${n.slideId} | ${n.slideTitle}] (${n.category})**: ${n.body}`);
    });
    return lines.join("\n");
  }

  copyMarkdownSummary() {
    const md = this.buildMarkdownSummary();
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(md).then(() => {
        this._toast.show("Copied slide review Markdown to clipboard");
      });
      return true;
    }
    window.prompt("Copy Slide Review Feedback:", md);
    return true;
  }

  render() {
    if (!this._listEl) return false;
    const total = this._notes.length;
    if (this._countBadge) {
      this._countBadge.textContent = String(total);
      this._countBadge.classList.toggle("empty", total === 0);
    }

    const currentId = this._currentSlide ? this._currentSlide.id : null;
    const currentCount = currentId ? this.getCountForSlide(currentId) : 0;
    if (this._tabCurrent) this._tabCurrent.textContent = `This Slide (${currentCount})`;
    if (this._tabAll) this._tabAll.textContent = `All Slides (${total})`;

    const visible = this._activeTab === "current"
      ? this._notes.filter((n) => n.slideId === currentId)
      : this._notes;

    if (visible.length === 0) {
      this._listEl.innerHTML = `
        <div class="callout info" style="font-size:12px;">
          No notes here yet. Log an issue, class split, or constant adjustment for <strong>${currentId || "this slide"}</strong>, then copy all feedback as Markdown.
        </div>
      `;
      return true;
    }

    this._listEl.innerHTML = "";
    visible.forEach((note) => {
      const card = document.createElement("div");
      card.className = "note-card";
      card.innerHTML = `
        <div class="note-card-top">
          <button type="button" class="note-slide-jump">${PseudocodeHighlighter.escapeHtml(note.slideId)}</button>
          <span class="note-tag">${PseudocodeHighlighter.escapeHtml(note.category)}</span>
          <button type="button" class="note-delete" title="Delete note">✕</button>
        </div>
        <div class="note-body">${PseudocodeHighlighter.escapeHtml(note.body)}</div>
      `;
      card.querySelector(".note-slide-jump").addEventListener("click", () => {
        this._onSelectSlide(note.slideId);
      });
      card.querySelector(".note-delete").addEventListener("click", () => {
        this.deleteNote(note.id);
      });
      this._listEl.appendChild(card);
    });
    return true;
  }
}

class SlideDeckController {
  constructor() {
    this._deckId = document.body.dataset.deckId || "default";
    this._deckTitle = document.body.dataset.deckTitle || document.title;
    this._slides = Array.from(document.querySelectorAll("section.slide"));
    this._slideMetas = this._slides.map((el, idx) => ({
      index: idx,
      id: el.dataset.slideId || `S${String(idx + 1).padStart(2, "0")}`,
      title: el.dataset.title || `Slide ${idx + 1}`,
      section: el.dataset.section || "Overview",
      status: el.dataset.status || "overview",
      element: el,
    }));
    this._currentIndex = 0;

    this._toast = new ToastNotifier();
    this._lightbox = new DiagramLightbox();
    this._sidebar = document.getElementById("deck-sidebar");
    this._sidebarList = document.getElementById("sidebar-list");
    this._stage = document.getElementById("deck-stage");
    this._progressBar = document.getElementById("topbar-progress");
    this._counterEl = document.getElementById("slide-counter");
    this._slideIdPill = document.getElementById("topbar-slide-id");
    this._prevBtn = document.getElementById("btn-prev");
    this._nextBtn = document.getElementById("btn-next");
    this._overviewModal = document.getElementById("overview-modal");
    this._overviewGrid = document.getElementById("overview-grid");

    this._notebook = new SlideReviewNotebook(
      this._deckId,
      this._deckTitle,
      (slideId) => this.goToSlideById(slideId),
      () => this._refreshSidebarBadges(),
      this._toast
    );

    PseudocodeHighlighter.formatAll(this._toast);
    this._buildSidebar();
    this._buildOverviewGrid();
    this._bindControls();
    this._restoreFromHash();
  }

  _buildSidebar() {
    if (!this._sidebarList) return false;
    this._sidebarList.innerHTML = "";
    let lastSection = null;

    this._slideMetas.forEach((meta) => {
      if (meta.section !== lastSection) {
        const groupEl = document.createElement("div");
        groupEl.className = "toc-group-label";
        groupEl.textContent = meta.section;
        this._sidebarList.appendChild(groupEl);
        lastSection = meta.section;
      }

      const item = document.createElement("button");
      item.type = "button";
      item.className = "toc-item";
      item.dataset.tocSlideId = meta.id;
      item.innerHTML = `
        <span class="toc-dot ${meta.status}"></span>
        <span class="toc-id">${PseudocodeHighlighter.escapeHtml(meta.id)}</span>
        <span class="toc-title">${PseudocodeHighlighter.escapeHtml(meta.title)}</span>
        <span class="toc-note-pip" style="display:none;">0</span>
      `;
      item.addEventListener("click", () => this.goToIndex(meta.index));
      this._sidebarList.appendChild(item);
    });

    this._refreshSidebarBadges();
    return true;
  }

  _refreshSidebarBadges() {
    this._slideMetas.forEach((meta) => {
      const count = this._notebook.getCountForSlide(meta.id);
      const item = this._sidebarList.querySelector(`[data-toc-slide-id="${meta.id}"]`);
      if (!item) return;
      const pip = item.querySelector(".toc-note-pip");
      if (pip) {
        pip.textContent = String(count);
        pip.style.display = count > 0 ? "inline-block" : "none";
      }
    });
    return true;
  }

  _buildOverviewGrid() {
    if (!this._overviewGrid) return false;
    this._overviewGrid.innerHTML = "";
    this._slideMetas.forEach((meta) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "overview-card";
      card.dataset.overviewSlideId = meta.id;
      card.innerHTML = `
        <div class="overview-card-top">
          <span class="toc-id">${PseudocodeHighlighter.escapeHtml(meta.id)}</span>
          <span class="status-pill ${meta.status}">${PseudocodeHighlighter.escapeHtml(meta.status)}</span>
        </div>
        <div class="overview-card-title">${PseudocodeHighlighter.escapeHtml(meta.title)}</div>
        <div class="overview-card-sub">${PseudocodeHighlighter.escapeHtml(meta.section)}</div>
      `;
      card.addEventListener("click", () => {
        this.goToIndex(meta.index);
        this.toggleOverview(false);
      });
      this._overviewGrid.appendChild(card);
    });
    return true;
  }

  _bindControls() {
    if (this._prevBtn) this._prevBtn.addEventListener("click", () => this.prev());
    if (this._nextBtn) this._nextBtn.addEventListener("click", () => this.next());

    const tocBtn = document.getElementById("btn-toggle-toc");
    if (tocBtn && this._sidebar) {
      tocBtn.addEventListener("click", () => {
        this._sidebar.classList.toggle("collapsed");
        tocBtn.classList.toggle("active", !this._sidebar.classList.contains("collapsed"));
      });
    }

    const overviewBtn = document.getElementById("btn-overview");
    if (overviewBtn) {
      overviewBtn.addEventListener("click", () => this.toggleOverview());
    }

    const overviewCloseBtn = document.getElementById("overview-close-btn");
    if (overviewCloseBtn) {
      overviewCloseBtn.addEventListener("click", () => this.toggleOverview(false));
    }

    const notesBtn = document.getElementById("btn-toggle-notes");
    if (notesBtn) {
      notesBtn.addEventListener("click", () => this._notebook.toggle());
    }

    if (this._slideIdPill) {
      this._slideIdPill.addEventListener("click", () => this.copyCurrentSlideRef());
    }

    document.querySelectorAll("[data-copy-slide-ref]").forEach((btn) => {
      btn.addEventListener("click", () => this.copyCurrentSlideRef());
    });

    document.querySelectorAll("[data-flag-slide]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._notebook.toggle(true);
        const ta = document.getElementById("notes-textarea");
        if (ta) ta.focus();
      });
    });

    window.addEventListener("hashchange", () => this._restoreFromHash());

    document.addEventListener("keydown", (e) => {
      const activeTag = document.activeElement ? document.activeElement.tagName : "";
      const isTyping = activeTag === "INPUT" || activeTag === "TEXTAREA" || activeTag === "SELECT";

      if (e.key === "Escape") {
        if (this._lightbox.isOpen()) {
          this._lightbox.close();
          return;
        }
        if (this._overviewModal && this._overviewModal.classList.contains("open")) {
          this.toggleOverview(false);
          return;
        }
      }

      if (isTyping) return;

      if (e.key === "ArrowRight" || e.key === "PageDown") {
        e.preventDefault();
        this.next();
      } else if (e.key === "ArrowLeft" || e.key === "PageUp") {
        e.preventDefault();
        this.prev();
      } else if (e.key === "Home") {
        e.preventDefault();
        this.goToIndex(0);
      } else if (e.key === "End") {
        e.preventDefault();
        this.goToIndex(this._slideMetas.length - 1);
      } else if (e.key.toLowerCase() === "g") {
        e.preventDefault();
        this.toggleOverview();
      } else if (e.key.toLowerCase() === "n") {
        e.preventDefault();
        this._notebook.toggle();
      }
    });
    return true;
  }

  _restoreFromHash() {
    const rawHash = window.location.hash.replace(/^#/, "").trim();
    if (!rawHash) {
      return this.goToIndex(0, false);
    }
    const found = this._slideMetas.find((m) => m.id.toLowerCase() === rawHash.toLowerCase());
    if (found) {
      return this.goToIndex(found.index, false);
    }
    return this.goToIndex(0, false);
  }

  goToSlideById(slideId) {
    const found = this._slideMetas.find((m) => m.id === slideId);
    if (!found) return false;
    return this.goToIndex(found.index);
  }

  goToIndex(index, updateHash = true) {
    if (index < 0 || index >= this._slideMetas.length) return false;
    this._currentIndex = index;

    this._slideMetas.forEach((meta, idx) => {
      meta.element.classList.toggle("active", idx === index);
      const tocEl = this._sidebarList.querySelector(`[data-toc-slide-id="${meta.id}"]`);
      if (tocEl) tocEl.classList.toggle("active", idx === index);
      const ovEl = this._overviewGrid.querySelector(`[data-overview-slide-id="${meta.id}"]`);
      if (ovEl) ovEl.classList.toggle("active", idx === index);
    });

    const active = this._slideMetas[index];
    if (this._counterEl) {
      const cur = String(index + 1).padStart(2, "0");
      const tot = String(this._slideMetas.length).padStart(2, "0");
      this._counterEl.textContent = `Slide ${cur} / ${tot}`;
    }
    if (this._slideIdPill) {
      this._slideIdPill.textContent = active.id;
      this._slideIdPill.title = `Click to copy slide reference [${active.id}]`;
    }
    if (this._progressBar) {
      const pct = ((index + 1) / this._slideMetas.length) * 100;
      this._progressBar.style.width = `${pct}%`;
    }
    if (this._prevBtn) this._prevBtn.disabled = index === 0;
    if (this._nextBtn) this._nextBtn.disabled = index === this._slideMetas.length - 1;

    if (this._stage) this._stage.scrollTop = 0;
    if (updateHash) {
      try {
        window.history.replaceState(null, "", `#${active.id}`);
      } catch (_err) {
        window.location.hash = active.id;
      }
    }

    this._notebook.setCurrentSlide(active);
    return true;
  }

  next() {
    return this.goToIndex(this._currentIndex + 1);
  }

  prev() {
    return this.goToIndex(this._currentIndex - 1);
  }

  toggleOverview(forceState) {
    if (!this._overviewModal) return false;
    const isOpen = this._overviewModal.classList.contains("open");
    const nextOpen = typeof forceState === "boolean" ? forceState : !isOpen;
    this._overviewModal.classList.toggle("open", nextOpen);
    return nextOpen;
  }

  copyCurrentSlideRef() {
    const active = this._slideMetas[this._currentIndex];
    const refText = `[${active.id} | ${active.title}]`;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(refText).then(() => {
        this._toast.show(`Copied ${refText}`);
      });
    } else {
      this._toast.show(refText);
    }
    return true;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (document.body.classList.contains("deck-body")) {
    window.resonantDeck = new SlideDeckController();
  }
});
