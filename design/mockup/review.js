/**
 * ResonantAudio — Side-by-Side A/B Filter Review Controller
 * Synchronized dual-track Web Audio playback with click-free 5ms A/B switching
 * and dual waveform canvases comparing Raw Microphone vs. Selected Filter Output.
 */

class ReviewConstants {
  static API_RECORDINGS = '/api/recordings';
  static SWITCH_RAMP_SEC = 0.005;
  static TRACK_A = 'A';
  static TRACK_B = 'B';
  static COLOR_RAW = '#38bdf8';
  static COLOR_RAW_FILL = 'rgba(56, 189, 248, 0.22)';
  static COLOR_PROC = '#2dce89';
  static COLOR_PROC_FILL = 'rgba(45, 206, 137, 0.22)';
  static COLOR_GRID = 'rgba(255, 255, 255, 0.06)';
  static COLOR_PLAYHEAD = '#f43f5e';
}

class WaveformRenderer {
  /**
   * Renders a mono AudioBuffer peak envelope and playhead onto a HiDPI canvas.
   */
  static draw(canvas, audioBuffer, progressRatio, strokeColor, fillColor) {
    if (!canvas) return false;
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(1, Math.floor(canvas.clientWidth));
    const height = Math.max(1, Math.floor(canvas.clientHeight));

    if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
      canvas.width = width * dpr;
      canvas.height = height * dpr;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) return false;

    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);

    // Subtle dB reference gridlines
    ctx.strokeStyle = ReviewConstants.COLOR_GRID;
    ctx.lineWidth = 1;
    for (const frac of [0.25, 0.5, 0.75]) {
      const y = Math.round(height * frac) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    }

    const midY = height * 0.5;
    if (audioBuffer && audioBuffer.length > 0) {
      const data = audioBuffer.getChannelData(0);
      const step = Math.max(1, Math.floor(data.length / width));

      ctx.beginPath();
      for (let x = 0; x < width; x++) {
        const start = x * step;
        const end = Math.min(data.length, start + step);
        let minVal = 1.0;
        let maxVal = -1.0;
        for (let i = start; i < end; i++) {
          const s = data[i];
          if (s < minVal) minVal = s;
          if (s > maxVal) maxVal = s;
        }
        if (minVal > maxVal) {
          minVal = 0;
          maxVal = 0;
        }
        const yTop = midY - maxVal * (height * 0.44);
        const yBot = midY - minVal * (height * 0.44);
        ctx.moveTo(x + 0.5, yTop);
        ctx.lineTo(x + 0.5, Math.max(yTop + 1, yBot));
      }
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 1.1;
      ctx.stroke();

      // Highlight played region tint
      const playX = Math.max(0, Math.min(width, progressRatio * width));
      if (playX > 0) {
        ctx.fillStyle = fillColor;
        ctx.fillRect(0, 0, playX, height);
      }

      // Synchronized playhead line
      ctx.strokeStyle = ReviewConstants.COLOR_PLAYHEAD;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(playX, 0);
      ctx.lineTo(playX, height);
      ctx.stroke();
    }

    ctx.restore();
    return true;
  }
}

class SideBySideReviewController {
  constructor() {
    this.takes = [];
    this.selectedTake = null;
    this.audioCtx = null;
    this.rawBuffer = null;
    this.procBuffer = null;
    this.rawSource = null;
    this.procSource = null;
    this.gainA = null;
    this.gainB = null;
    this.masterGain = null;

    this.activeTrack = ReviewConstants.TRACK_B;
    this.isPlaying = false;
    this.isLooping = false;
    this.offsetSec = 0;
    this.startCtxTime = 0;
    this.rafId = null;

    this._bindDom();
    this._bindKeyboard();
    this.refreshTakes();
  }

  _bindDom() {
    this.els = {
      sidebarCount: document.getElementById('sidebar-count'),
      takesList: document.getElementById('takes-list'),
      emptyState: document.getElementById('empty-state'),
      reviewContent: document.getElementById('review-content'),
      btnRefresh: document.getElementById('btn-refresh-takes'),
      btnPlay: document.getElementById('btn-play'),
      btnStop: document.getElementById('btn-stop'),
      btnLoop: document.getElementById('btn-loop'),
      btnA: document.getElementById('btn-listen-a'),
      btnB: document.getElementById('btn-listen-b'),
      volSlider: document.getElementById('vol-slider'),
      timeReadout: document.getElementById('time-readout'),
      cardA: document.getElementById('card-track-a'),
      cardB: document.getElementById('card-track-b'),
      trackBTitle: document.getElementById('track-b-title'),
      dlRaw: document.getElementById('dl-raw'),
      dlProc: document.getElementById('dl-proc'),
      waveRaw: document.getElementById('wave-raw'),
      waveProc: document.getElementById('wave-proc'),
      statRawPeak: document.getElementById('stat-raw-peak'),
      statRawRms: document.getElementById('stat-raw-rms'),
      statProcPeak: document.getElementById('stat-proc-peak'),
      statProcRms: document.getElementById('stat-proc-rms'),
      kpiMic: document.getElementById('kpi-mic'),
      kpiAudition: document.getElementById('kpi-audition'),
      kpiPeakDelta: document.getElementById('kpi-peak-delta'),
      kpiRmsDelta: document.getElementById('kpi-rms-delta'),
      kpiSr: document.getElementById('kpi-sr'),
      kpiFrames: document.getElementById('kpi-frames'),
      snapshotGrid: document.getElementById('snapshot-grid'),
    };

    this.els.btnRefresh.addEventListener('click', () => this.refreshTakes());
    this.els.btnPlay.addEventListener('click', () => this.togglePlay());
    this.els.btnStop.addEventListener('click', () => this.stopPlayback(true));
    this.els.btnLoop.addEventListener('click', () => this.toggleLoop());
    this.els.btnA.addEventListener('click', () => this.setActiveTrack(ReviewConstants.TRACK_A));
    this.els.btnB.addEventListener('click', () => this.setActiveTrack(ReviewConstants.TRACK_B));

    this.els.volSlider.addEventListener('input', () => {
      if (this.masterGain && this.audioCtx) {
        this.masterGain.gain.setTargetAtTime(
          parseFloat(this.els.volSlider.value),
          this.audioCtx.currentTime,
          0.01
        );
      }
    });

    const handleSeek = (ev, canvas) => {
      const duration = this.getDurationSec();
      if (duration <= 0) return;
      const rect = canvas.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      this.seekTo(ratio * duration);
    };

    this.els.waveRaw.addEventListener('click', (e) => handleSeek(e, this.els.waveRaw));
    this.els.waveProc.addEventListener('click', (e) => handleSeek(e, this.els.waveProc));
    window.addEventListener('resize', () => this._renderWaveforms());
    return true;
  }

  _bindKeyboard() {
    window.addEventListener('keydown', (e) => {
      if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
      if (e.code === 'Space') {
        e.preventDefault();
        this.togglePlay();
      } else if (e.key === 'a' || e.key === 'A') {
        this.setActiveTrack(ReviewConstants.TRACK_A);
      } else if (e.key === 'b' || e.key === 'B') {
        this.setActiveTrack(ReviewConstants.TRACK_B);
      } else if (e.code === 'Tab') {
        e.preventDefault();
        const next = this.activeTrack === ReviewConstants.TRACK_A
          ? ReviewConstants.TRACK_B
          : ReviewConstants.TRACK_A;
        this.setActiveTrack(next);
      } else if (e.key === 'l' || e.key === 'L') {
        this.toggleLoop();
      }
    });
    return true;
  }

  _ensureAudioContext() {
    if (!this.audioCtx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.audioCtx = new AudioCtx();
      this.gainA = this.audioCtx.createGain();
      this.gainB = this.audioCtx.createGain();
      this.masterGain = this.audioCtx.createGain();
      this.masterGain.gain.value = parseFloat(this.els.volSlider.value || '1.0');
      this.gainA.connect(this.masterGain);
      this.gainB.connect(this.masterGain);
      this.masterGain.connect(this.audioCtx.destination);
      this._applyTrackGains(true);
    }
    if (this.audioCtx.state === 'suspended') {
      this.audioCtx.resume();
    }
    return this.audioCtx;
  }

  async refreshTakes(preferredId = null) {
    try {
      const res = await fetch(ReviewConstants.API_RECORDINGS, { cache: 'no-store' });
      const json = await res.json();
      const list = (json && json.data && Array.isArray(json.data.recordings))
        ? json.data.recordings
        : [];
      this.takes = list;
      this.els.sidebarCount.textContent = String(list.length);
      this._renderSidebar();

      if (list.length === 0) {
        this.selectedTake = null;
        this.stopPlayback(true);
        this.els.emptyState.style.display = 'block';
        this.els.reviewContent.style.display = 'none';
        return true;
      }

      const urlId = new URLSearchParams(window.location.search).get('id');
      const targetId = preferredId || (this.selectedTake && this.selectedTake.recording_id) || urlId;
      const found = list.find((t) => t.recording_id === targetId) || list[0];
      await this.selectTake(found);
      return true;
    } catch (_err) {
      this.els.takesList.innerHTML =
        '<div style="color:#fda4af; font-size:12px; padding:10px;">Unable to contact Python backend at /api/recordings.</div>';
      return false;
    }
  }

  _renderSidebar() {
    this.els.takesList.innerHTML = '';
    for (const take of this.takes) {
      const card = document.createElement('div');
      card.className = 'take-card' + (this.selectedTake && this.selectedTake.recording_id === take.recording_id ? ' active' : '');
      const deltaStr = `${take.rms_delta_db >= 0 ? '+' : ''}${Number(take.rms_delta_db).toFixed(1)} dB RMS`;
      const created = take.created_iso ? new Date(take.created_iso).toLocaleString() : take.recording_id;
      const envBadge = take.environment_mode === 'implemented_only'
        ? '<span class="take-env-badge">🧪 Test Env</span>'
        : '';

      const micLabel = take.input_device_name
        || (take.node_params_snapshot && take.node_params_snapshot.input && take.node_params_snapshot.input.params && take.node_params_snapshot.input.params.dev)
        || '';
      card.innerHTML = `
        <div class="take-card-top">
          <div class="take-label" title="${take.audition_label}">${take.audition_label || take.recording_id}</div>
          <button class="take-delete-btn" title="Delete recording">×</button>
        </div>
        <div class="take-meta">
          <span>${Number(take.duration_sec).toFixed(2)} s</span>
          <span>${deltaStr}</span>
        </div>
        ${micLabel ? `<div class="take-time" title="${micLabel}">🎙️ ${micLabel}</div>` : ''}
        <div class="take-time">${created}</div>
        ${envBadge}
      `;

      card.addEventListener('click', (e) => {
        if (e.target && e.target.classList.contains('take-delete-btn')) return;
        this.selectTake(take);
      });

      const delBtn = card.querySelector('.take-delete-btn');
      delBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        await this.deleteTake(take.recording_id);
      });

      this.els.takesList.appendChild(card);
    }
    return true;
  }

  async deleteTake(recId) {
    try {
      const res = await fetch(`${ReviewConstants.API_RECORDINGS}/${encodeURIComponent(recId)}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        if (this.selectedTake && this.selectedTake.recording_id === recId) {
          this.stopPlayback(true);
          this.selectedTake = null;
        }
        await this.refreshTakes();
      }
      return res.ok;
    } catch (_err) {
      return false;
    }
  }

  async selectTake(take) {
    this.stopPlayback(true);
    this.selectedTake = take;
    this._renderSidebar();

    this.els.emptyState.style.display = 'none';
    this.els.reviewContent.style.display = 'flex';

    // Populate metadata & quantitative stats
    const envSuffix = take.environment_mode === 'implemented_only' ? ' · [🧪 Test Env]' : '';
    this.els.trackBTitle.textContent = `${take.audition_label || 'Selected Monitor Output'}${envSuffix}`;
    this.els.btnB.textContent = `B · ${take.audition_label || 'Selected Filter'}`;
    this.els.dlRaw.href = take.raw_audio_url;
    this.els.dlProc.href = take.processed_audio_url;

    this.els.statRawPeak.textContent = `${Number(take.raw_peak_dbfs).toFixed(2)} dBFS`;
    this.els.statRawRms.textContent = `${Number(take.raw_rms_dbfs).toFixed(2)} dBFS`;
    this.els.statProcPeak.textContent = `${Number(take.proc_peak_dbfs).toFixed(2)} dBFS`;
    this.els.statProcRms.textContent = `${Number(take.proc_rms_dbfs).toFixed(2)} dBFS`;

    const micName = take.input_device_name
      || (take.node_params_snapshot && take.node_params_snapshot.input && take.node_params_snapshot.input.params && take.node_params_snapshot.input.params.dev)
      || 'Default Microphone';
    if (this.els.kpiMic) {
      this.els.kpiMic.textContent = micName;
      this.els.kpiMic.title = micName;
    }
    this.els.kpiAudition.textContent = take.audition_label || 'Master Output';
    this.els.kpiPeakDelta.textContent = `${take.peak_delta_db >= 0 ? '+' : ''}${Number(take.peak_delta_db).toFixed(2)} dB`;
    this.els.kpiRmsDelta.textContent = `${take.rms_delta_db >= 0 ? '+' : ''}${Number(take.rms_delta_db).toFixed(2)} dB`;
    this.els.kpiSr.textContent = `${Number(take.sample_rate || 48000).toLocaleString()} Hz`;
    this.els.kpiFrames.textContent = Number(take.frame_count || 0).toLocaleString();

    this._renderSnapshot(take);

    // Fetch and decode both WAV buffers in parallel
    const ctx = this._ensureAudioContext();
    try {
      const [rawResp, procResp] = await Promise.all([
        fetch(take.raw_audio_url, { cache: 'no-store' }),
        fetch(take.processed_audio_url, { cache: 'no-store' }),
      ]);
      const [rawArr, procArr] = await Promise.all([
        rawResp.arrayBuffer(),
        procResp.arrayBuffer(),
      ]);
      const [rawBuf, procBuf] = await Promise.all([
        ctx.decodeAudioData(rawArr),
        ctx.decodeAudioData(procArr),
      ]);
      this.rawBuffer = rawBuf;
      this.procBuffer = procBuf;
      this.offsetSec = 0;
      this._updateTimeReadout();
      this._renderWaveforms();
      this.setActiveTrack(this.activeTrack);
      return true;
    } catch (_err) {
      this.rawBuffer = null;
      this.procBuffer = null;
      this._renderWaveforms();
      return false;
    }
  }

  _renderSnapshot(take) {
    this.els.snapshotGrid.innerHTML = '';
    const snap = take.node_params_snapshot || {};
    const selectedSet = new Set(take.selected_node_ids || []);
    const entries = Object.entries(snap).filter(([k]) => k !== 'user_note');

    if (entries.length === 0) {
      this.els.snapshotGrid.innerHTML = '<div style="color:var(--text-dim); font-size:12px;">No node parameter metadata captured.</div>';
      return true;
    }

    for (const [nodeId, info] of entries) {
      const card = document.createElement('div');
      card.className = 'snap-node' + (selectedSet.has(nodeId) ? ' is-selected' : '');
      const enabled = info && info.enabled !== false;
      const paramsObj = (info && info.params) ? info.params : {};
      const paramPairs = Object.entries(paramsObj)
        .filter(([, v]) => typeof v !== 'object')
        .map(([k, v]) => `${k}: ${v}`)
        .join(' · ') || 'Default passthrough';

      card.innerHTML = `
        <div class="snap-node-head">
          <span>${nodeId}</span>
          <span class="snap-status ${enabled ? '' : 'off'}">${enabled ? 'ACTIVE' : 'BYPASSED'}</span>
        </div>
        <div class="snap-params">${paramPairs}</div>
      `;
      this.els.snapshotGrid.appendChild(card);
    }
    return true;
  }

  getDurationSec() {
    if (!this.rawBuffer || !this.procBuffer) return 0;
    return Math.min(this.rawBuffer.duration, this.procBuffer.duration);
  }

  getCurrentPositionSec() {
    const duration = this.getDurationSec();
    if (duration <= 0) return 0;
    if (!this.isPlaying || !this.audioCtx) return Math.min(this.offsetSec, duration);
    const elapsed = this.audioCtx.currentTime - this.startCtxTime;
    const pos = this.offsetSec + elapsed;
    if (this.isLooping) return pos % duration;
    return Math.min(pos, duration);
  }

  setActiveTrack(track) {
    this.activeTrack = track === ReviewConstants.TRACK_A ? ReviewConstants.TRACK_A : ReviewConstants.TRACK_B;
    const isA = this.activeTrack === ReviewConstants.TRACK_A;

    this.els.btnA.className = 'ab-btn' + (isA ? ' active-a' : '');
    this.els.btnB.className = 'ab-btn' + (!isA ? ' active-b' : '');
    this.els.cardA.className = 'track-card' + (isA ? ' listening-a' : '');
    this.els.cardB.className = 'track-card' + (!isA ? ' listening-b' : '');
    this._applyTrackGains(false);
    return true;
  }

  _applyTrackGains(immediate) {
    if (!this.audioCtx || !this.gainA || !this.gainB) return false;
    const targetA = this.activeTrack === ReviewConstants.TRACK_A ? 1.0 : 0.0;
    const targetB = this.activeTrack === ReviewConstants.TRACK_B ? 1.0 : 0.0;
    const now = this.audioCtx.currentTime;
    if (immediate) {
      this.gainA.gain.setValueAtTime(targetA, now);
      this.gainB.gain.setValueAtTime(targetB, now);
    } else {
      this.gainA.gain.setTargetAtTime(targetA, now, ReviewConstants.SWITCH_RAMP_SEC);
      this.gainB.gain.setTargetAtTime(targetB, now, ReviewConstants.SWITCH_RAMP_SEC);
    }
    return true;
  }

  togglePlay() {
    if (this.isPlaying) {
      this.offsetSec = this.getCurrentPositionSec();
      this.stopPlayback(false);
    } else {
      this.startPlayback();
    }
    return this.isPlaying;
  }

  startPlayback() {
    const duration = this.getDurationSec();
    if (!this.rawBuffer || !this.procBuffer || duration <= 0) return false;

    const ctx = this._ensureAudioContext();
    this._teardownSources();

    if (this.offsetSec >= duration - 0.01) {
      this.offsetSec = 0;
    }

    const srcA = ctx.createBufferSource();
    const srcB = ctx.createBufferSource();
    srcA.buffer = this.rawBuffer;
    srcB.buffer = this.procBuffer;
    srcA.loop = this.isLooping;
    srcB.loop = this.isLooping;
    srcA.connect(this.gainA);
    srcB.connect(this.gainB);

    const startAt = ctx.currentTime + 0.015;
    srcA.start(startAt, this.offsetSec);
    srcB.start(startAt, this.offsetSec);

    srcA.onended = () => {
      if (this.rawSource === srcA && !this.isLooping) {
        this.isPlaying = false;
        this.offsetSec = 0;
        this.els.btnPlay.textContent = '▶ Play';
        this._cancelRaf();
        this._updateTimeReadout();
        this._renderWaveforms();
      }
    };

    this.rawSource = srcA;
    this.procSource = srcB;
    this.startCtxTime = startAt;
    this.isPlaying = true;
    this.els.btnPlay.textContent = '⏸ Pause';
    this._applyTrackGains(true);
    this._scheduleRaf();
    return true;
  }

  stopPlayback(resetToZero) {
    this._teardownSources();
    this.isPlaying = false;
    if (resetToZero) this.offsetSec = 0;
    this.els.btnPlay.textContent = '▶ Play';
    this._cancelRaf();
    this._updateTimeReadout();
    this._renderWaveforms();
    return true;
  }

  seekTo(targetSec) {
    const duration = this.getDurationSec();
    this.offsetSec = Math.max(0, Math.min(duration, targetSec));
    if (this.isPlaying) {
      this.startPlayback();
    } else {
      this._updateTimeReadout();
      this._renderWaveforms();
    }
    return true;
  }

  toggleLoop() {
    this.isLooping = !this.isLooping;
    this.els.btnLoop.textContent = `🔁 Loop: ${this.isLooping ? 'ON' : 'OFF'}`;
    this.els.btnLoop.classList.toggle('is-on', this.isLooping);
    if (this.rawSource) this.rawSource.loop = this.isLooping;
    if (this.procSource) this.procSource.loop = this.isLooping;
    return this.isLooping;
  }

  _teardownSources() {
    for (const src of [this.rawSource, this.procSource]) {
      if (src) {
        try { src.onended = null; src.stop(); src.disconnect(); } catch (_err) { /* ignore */ }
      }
    }
    this.rawSource = null;
    this.procSource = null;
    return true;
  }

  _scheduleRaf() {
    this._cancelRaf();
    const tick = () => {
      this._updateTimeReadout();
      this._renderWaveforms();
      if (this.isPlaying) {
        this.rafId = requestAnimationFrame(tick);
      }
    };
    this.rafId = requestAnimationFrame(tick);
    return true;
  }

  _cancelRaf() {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    return true;
  }

  _formatTime(sec) {
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    return `${mins}:${rem < 10 ? '0' : ''}${rem.toFixed(2)}`;
  }

  _updateTimeReadout() {
    const pos = this.getCurrentPositionSec();
    const dur = this.getDurationSec();
    this.els.timeReadout.textContent = `${this._formatTime(pos)} / ${this._formatTime(dur)}`;
    return true;
  }

  _renderWaveforms() {
    const dur = this.getDurationSec();
    const ratio = dur > 0 ? this.getCurrentPositionSec() / dur : 0;
    WaveformRenderer.draw(
      this.els.waveRaw,
      this.rawBuffer,
      ratio,
      ReviewConstants.COLOR_RAW,
      ReviewConstants.COLOR_RAW_FILL
    );
    WaveformRenderer.draw(
      this.els.waveProc,
      this.procBuffer,
      ratio,
      ReviewConstants.COLOR_PROC,
      ReviewConstants.COLOR_PROC_FILL
    );
    return true;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.reviewController = new SideBySideReviewController();
});
