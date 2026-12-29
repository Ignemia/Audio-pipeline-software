# DSP Research Dossier: Telemetry Streaming (SSE) & Level Metering — Milestones 04 / 07

> **Simply Voice classes (built, M04)**: `TelemetryStreamService`, `SseClientRegistry`, `SseClientChannel`, `SsePacketSerializer` in `src/api/`; consumer `frontend/webapp/src/workstation/telemetryStreamClient.ts` (used by `telemetryFeed.ts`). The SSE layer is reused by the M13 VAD hook (13-003) and the spectrum stream.
> **Status**: Streaming half complete (research for plan M04 v2). Metering/timing half (M07) added 2026-12-09 (section 5).
> Full working dossier and source archive: `agent_memory/artifacts/dossiers/m04_telemetry_streaming/` (local, untracked).

---

## 1. Verified Bibliography

| # | Source | Canonical URL | Used for |
| :- | :--- | :--- | :--- |
| **[TS-1]** | WHATWG HTML Standard §9.2, Server-sent events | https://html.spec.whatwg.org/multipage/server-sent-events.html | wire format, `retry`, `Last-Event-ID` |
| **[TS-2]** | MDN, Using server-sent events | https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events | 6-connection HTTP/1.1 limit; HTTP/2 default 100 streams |
| **[TS-3]** | Loreto et al., RFC 6202, Long Polling and Streaming in Bidirectional HTTP (2011) | https://www.rfc-editor.org/rfc/rfc6202 | HTTP streaming (chunked/EOF), buffering issues |
| **[TS-4]** | Fette & Melnikov, RFC 6455, The WebSocket Protocol (2011) | https://www.rfc-editor.org/rfc/rfc6455 | WebSocket alternative (rejected) |
| **[TS-5]** | Fielding et al., RFC 9112, HTTP/1.1 (2022); Thomson & Benfield, RFC 9113, HTTP/2 (2022) | https://www.rfc-editor.org/rfc/rfc9112 , https://www.rfc-editor.org/rfc/rfc9113 | chunked coding; stream multiplexing |
| **[TS-6]** | Python docs, `http.server` (`ThreadingHTTPServer`) and `socketserver` | https://docs.python.org/3/library/http.server.html | thread-per-request server model |
| **[TS-7]** | EBU Tech 3341 (2023), Loudness Metering: 'EBU Mode' metering | https://tech.ebu.ch/docs/tech/tech3341.pdf | Momentary 0.4 s / Short-term 3 s windows; live-meter update ≥ 10 Hz (S) / ≥ 1 Hz (I) |
| **[TS-8]** | EBU R 128 (2023); ITU-R BS.1770-5 (2023) | https://tech.ebu.ch/docs/r/r128.pdf , https://www.itu.int/rec/R-REC-BS.1770 | −1 dBTP true-peak ceiling; K-weighting; true-peak oversampling |
| **[TS-9]** | MDN, Window.requestAnimationFrame(); W3C Page Visibility Level 2 | https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame , https://www.w3.org/TR/page-visibility-2/ | render at display refresh; hidden-tab throttling |

Not obtainable: IEC 60268-10 (PPM) and IEC 60268-18 (digital peak) are paid standards; display ballistics are therefore set by project constants, not claimed from IEC.

## 2. Findings

1. **SSE over WebSocket** for one-way telemetry: plain HTTP, built-in reconnection (`retry`, `Last-Event-ID`) [TS-1, TS-2]; WebSocket's bidirectionality is unused [TS-4].
2. **Connection budget**: browsers allow ~6 HTTP/1.1 connections per origin [TS-2]; our stdlib server is HTTP/1.1 [TS-6], so the webapp opens **one** shared EventSource and caps total server clients (8).
3. **Thread cost**: `ThreadingHTTPServer` dedicates a thread per request [TS-6]; each SSE client holds one thread for its lifetime.
4. **Rate**: EBU minimum live-meter refresh is 10 Hz for Short-term loudness [TS-7]; stream at 30 Hz, render once per animation frame [TS-9]; the 160 ms poll used before M04 (~6 Hz) is below the EBU minimum and is why meters looked sluggish. It remains only as the fallback.
5. **Backpressure**: telemetry is latest-wins: bounded per-client queue (2), drop-oldest, never block the producer; a client whose socket write stalls for 5 s is disconnected.
6. **Hidden tabs**: drop packets while hidden, resync on `visibilitychange` [TS-9].
7. **Server must flush** after every event and send `Cache-Control: no-cache`; keep-alive comment every 15 s [TS-1, TS-3].

## 3. Parameter Matrix

| Parameter | Value | Source |
| :--- | :--- | :--- |
| Stream rate | 30 Hz | [TS-7, TS-9] |
| Per-client queue | 2 packets, drop-oldest (`SseStreamConstants.CHANNEL_CAPACITY`; the 30 is the VAD hook's) | design |
| Max clients | 8 | [TS-2, TS-6] |
| `retry` | 1000 ms | [TS-1] |
| Keep-alive comment | 15 s | [TS-1] |
| Slow-client disconnect | 5 s socket write timeout | design |
| Poll fallback | 160 ms (`TELEMETRY_POLL_MS`), only when the stream is refused or keeps failing; retried after 10 s | existing code |

## 4. Mapping to Code
Built: `TelemetryStreamService` (30 Hz publisher thread) reads the newest packet of `TelemetryCollectorService` (it keeps only that one; `TelemetryConstants.EMIT_INTERVAL_MS`, about 16.7 ms, makes two packets per read) and fans it out through `SseClientRegistry`; route `GET /api/telemetry/stream`, served by `SimplyVoiceHttpRequestHandler` behind `HttpControlServerService`; webapp client `TelemetryStreamClient`. Plan: `docs/plans/m04_telemetry_stream_plan.md`.

## 5. M07 — dBFS Metering & Node Timing (added 2026-12-09)

| # | Source | URL | Used for |
| :- | :--- | :--- | :--- |
| **[TS-10]** | Microsoft Learn, "Acquiring high-resolution time stamps" | https://learn.microsoft.com/en-us/windows/win32/sysinfo/acquiring-high-resolution-time-stamps | QueryPerformanceCounter: ≤ 1 µs resolution, not UTC-synchronized |
| **[TS-11]** | Python docs, `time.perf_counter_ns` | https://docs.python.org/3/library/time.html | project clock for node timing |

- `time.perf_counter_ns` (backed by QueryPerformanceCounter on Windows) is right for durations, not for cross-process timestamps [TS-10, TS-11]. Budget statistics should use percentiles (p95/p99), not only means (design guidance).
- Peak/RMS dBFS are project definitions; AES17 / IEC 61606 / IEC 60268-10/-17/-18 are paywalled and not verified. True-peak and loudness are BS.1770/R 128 topics [TS-7, TS-8] and are not part of the meter stream.
- Audit of [`pipeline_metering_and_lifecycle.md`](./pipeline_metering_and_lifecycle.md): no DOIs (uncited, descriptive of code); 5 stale code paths corrected 2026-12-09.

