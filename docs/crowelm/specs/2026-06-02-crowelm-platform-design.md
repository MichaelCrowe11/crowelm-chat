# CroweLM Platform — Design Spec

**Date:** 2026-06-02
**Status:** Draft for review
**Author:** Michael Crowe + Claude

---

## Context

CroweLM is the front-facing, sovereign AI chat product — an Open WebUI fork
(`github.com/MichaelCrowe11/crowelm-chat`) running on GCP VM `crowelm-chat`
(`34.135.105.27:3000`), wired to the DeepParallel gateway (`:8013`, launchd
`com.crowelogic.deepparallel-gateway`) which serves 10 `crowelm-*` tiers over an
OpenAI-compatible API. The rebrand (gold-on-ink theme, official Crowe corporate
mark, Free/Pro/Max tier gating) is already live.

This spec covers the next initiative: making CroweLM feel like a distinctive,
sovereign **platform** rather than a re-skinned chat. It is delivered as **one
phased document** (per the owner's request to keep it a single spec) on a
**gateway-centric architecture**.

### Front-facing name

The product name is **CroweLM** (not "CroweLM Chat"). Open WebUI's
`backend/open_webui/env.py:771-773` appends `" (Open WebUI)"` to any custom
`WEBUI_NAME`; this suffix is removed and `WEBUI_NAME` set to `CroweLM`. Applied at
the next image rebuild + deploy (batched, not a standalone container recreate).

---

## North-star architecture — the Crowe Streaming Protocol

The unifying idea: the **DeepParallel gateway** emits one enriched event stream —
the **Crowe Streaming Protocol (CSP)** — a superset of OpenAI SSE. The CLI, the
web app, and external callers all consume the *same* protocol. The web frontend
becomes a thin renderer of CSP; connectors/apps are orchestrated gateway-side and
surfaced through a branded App Hub. This keeps frontend changes **additive** (low
upstream merge pain) and reuses the gateway the CLI already speaks to.

### CSP event types (SSE `data:` frames, OpenAI-compatible superset)

Standard OpenAI fields are preserved so any stock client still works. CroweLM
clients additionally understand a `crowe` extension object on chunks, plus new
event kinds:

| Event | Purpose |
|-------|---------|
| `delta.content` | normal token (unchanged from OpenAI) |
| `crowe.reasoning` | reasoning/thinking token (renders in the dim reasoning panel) |
| `crowe.stage` | `{stage, status}` — drives the staged progress chips (Plan/Reason/Read KB/Write code/Synthesize) |
| `crowe.code` | `{file, lang, delta}` — code-block stream (drives the live code block) |
| `crowe.tool` | `{connector, action, status}` — connector/MCP call lifecycle |
| `crowe.telemetry` | `{ttft, tokens, tps, reasoning_tokens, elapsed, cost}` — footer |
| `crowe.citation` | grounded source ref (reuses existing citation-chip work) |

**Design rule:** stock OpenAI clients ignore unknown `crowe.*` fields; CSP is
backward-compatible. If the gateway can't enrich (e.g., a backend that doesn't
emit reasoning), the stream degrades gracefully to plain `delta.content`.

### Units (each independently understandable + testable)

- **Gateway: CSP emitter** — wraps backend model streams, normalizes them to CSP.
  Input: backend SSE. Output: CSP SSE. Owns reasoning/stage/telemetry derivation.
- **Gateway: Connector broker** — registry of MCP servers (URL/stdio), OAuth token
  store, per-call brokering, scope enforcement. Exposes `crowe.tool` events.
- **Frontend: CSP renderer** — additive Svelte layer that reads CSP and renders the
  five streaming elements. Falls back to stock rendering on plain OpenAI streams.
- **Frontend: App Hub** — catalog UI (browse/installed/custom/publish), connector
  modal, install actions. Talks to the gateway connector-broker + a catalog API.
- **Catalog service** — serves the app/connector catalog (first-party + curated
  third-party manifests), backed by a static manifest store initially.

---

## Phase 1 — The Crowe Streaming Experience

Bring the CLI's streaming character to the web. Five elements, all additive Svelte
components reading CSP (with graceful fallback to stock streaming):

1. **Gold thinking spinner** — canvas sine-wave bars with a wall-clock-driven gold
   crest + hue drift through the CLI palette (`#bfa669 → #d4a645 → #e8c87a →
   #a8915a`). Faithful port of `cli/branding.py:52-129` `ThinkingSpinner`. Shown
   while `crowe.stage` is active and before/between content tokens.
2. **Live reasoning panel** — dim, collapsible; streams `crowe.reasoning` tokens;
   auto-collapses to a "Thought for Xs · N reasoning tokens" summary when
   `delta.content` begins. Mirrors `renderer.py:236-281`.
3. **Staged progress chips** — `Plan → Reason → Read KB → Write code →
   Synthesize`, advanced by `crowe.stage` events; active chip lit gold.
4. **Live code block** — `crowe.code` deltas typed into a syntax-highlighted block
   with a glowing gold caret + "writing…" indicator; finalizes to a normal code
   block at stage end.
5. **Telemetry footer** — `crowe.telemetry`: TTFT · tokens · tok/s · elapsed ·
   reasoning tokens · cost (`sovereign · $0.00` for sovereign tiers).

Plus: **gold response panel/header** (uppercase `◆ CROWELM · <TIER>` label, gold
framing on ink) wrapping the assistant turn.

**Fallback:** if the gateway emits only plain OpenAI SSE, the renderer shows the
normal markdown stream — no spinner/reasoning/telemetry. No hard dependency.

---

## Phase 2 — App Hub + Connectors

A branded gallery + connector system, built on Open WebUI's existing
Tools/Functions/Pipelines + MCP support, fronted by gold-on-ink UI.

### App Hub (catalog UI)
- Tabs: **Browse · Installed · Custom · Publish ↗**
- Filters: All · Crowe Apps · Connectors · Tools · Agents
- Search; **featured spotlight**; cards with logo, description, **tier badge**
  (Free/Pro/Max), rating/install count, install/connect state.
- **First-party Crowe apps** carry the official Crowe mark: Mycology KB, Crowe CAD,
  Research Engine, Crowe Domains, Crowe Treasury, Crowe Code — each an installable
  capability backed by an MCP server / the gateway.
- **Connectors** (third-party, real brand logos on light chips): Gmail, GitHub,
  Slack, Google Drive, Notion, Postgres — `MCP · OAuth` or `MCP · URL`.

### Connector modal ("Add Custom MCP")
Gold-on-ink, modeled on Cursor's dialog: **Access** scope (Just me / Team /
**Tier: Pro & Max**), **Name**, **Type** (URL | Command), **Server URL**,
**Headers**, **Client ID/Secret** (OAuth), footer **← Browse Hub · Edit JSON ·
Cancel · Add MCP**.

### Gating integration (the key reuse)
The **Access scope** and **tier badge** map directly onto the Free/Pro/Max groups
already built into the fork. One auth model powers: the paywall, catalog
visibility, and connector access. A Free user browsing sees Pro/Max apps as
upgrade prompts — the catalog *is* the upgrade funnel.

### Connector broker (gateway-side)
- MCP server registry (per user/team/tier scope), OAuth token vault, call
  brokering, scope checks. Emits `crowe.tool` lifecycle events into CSP so the
  frontend can show connector activity inline in the stream.

---

## Phase 3 — Publish (CroweLM as a provider)

The **Publish ↗** tab: expose CroweLM agents/apps to *external* platforms.
- **MCP server export** — a CroweLM app published as an MCP endpoint others
  (Claude, IDEs) can add.
- **OpenAI-compatible + ChatGPT Actions** — the gateway's existing
  `/v1/chat/completions` + an OpenAPI manifest so CroweLM is callable as a ChatGPT
  app/Action.
This phase is **last** and depends on Phases 1-2; specified here for completeness
but built only after the consumer side is solid.

---

## Data flow (happy path, Phase 1+2)

```
User prompt → CroweLM frontend → gateway /v1/chat/completions (CSP mode)
  gateway: route to tier backend; if connectors in scope, broker MCP calls
  gateway → CSP SSE: stage(plan) → reasoning… → stage(read_kb) → tool(mycology) →
            stage(write_code) → code deltas → content deltas → telemetry → [DONE]
  frontend CSP renderer: spinner → reasoning panel → chips → code block →
            answer → telemetry footer
```

## Error handling

- **Gateway/backend timeout or empty** (the blank-response failure mode observed
  under build CPU contention): renderer shows an explicit "model returned no
  output — retry" state, never a silent blank. Telemetry footer always renders
  even on error (with `finish_reason`).
- **Connector auth failure**: `crowe.tool` emits `status:error`; inline chip shows
  "couldn't reach <connector>", answer continues without it.
- **CSP unsupported by a backend**: graceful fallback to plain OpenAI rendering.
- **Catalog/App Hub offline**: hub shows cached manifest + a degraded banner;
  chat unaffected.

## Testing

- **CSP contract tests** — gateway emits well-formed CSP for: reasoning model,
  non-reasoning model, code-heavy answer, connector call, error/empty. Golden SSE
  fixtures.
- **Renderer unit tests** — each of the 5 components against fixture CSP streams,
  incl. the fallback (plain OpenAI) path.
- **Gating tests** — Free/Pro/Max user sees only in-scope apps/connectors;
  out-of-scope install blocked with upgrade prompt.
- **Connector broker tests** — scope enforcement, OAuth token isolation, MCP
  URL vs Command.
- **E2E smoke** — prompt → streamed answer with spinner/reasoning/code/telemetry
  visible; install a connector; use it in a turn.

---

## Out of scope (this spec)

- Voice/read-aloud (separate, already live on mycology).
- Billing/Stripe upgrade flow wiring (gating exists; checkout is its own task).
- Net-new first-party apps (we wrap existing portfolio apps, not build new ones).
- Mobile-native clients.

## Risks / watch-items

- **Upstream merge pain** — mitigated by keeping frontend additive + intelligence
  gateway-side; isolate CroweLM components under a `lib/components/crowe/` namespace.
- **CSP scope creep** — keep the protocol minimal (the 7 event types); resist
  per-feature events.
- **Connector security** — OAuth secrets live in the gateway vault, never the
  browser; scope checks server-side only.
- **Canvas spinner perf on low-end clients** — wall-clock driven; cap FPS; respect
  `prefers-reduced-motion`.

---

## Build sequence

1. **Branding finalize** — env.py suffix removal + `WEBUI_NAME=CroweLM`, baked at
   next rebuild/deploy.
2. **Phase 1** — CSP emitter (gateway) + CSP renderer (frontend), the 5 elements.
3. **Phase 2** — connector broker + catalog service + App Hub UI + connector modal,
   gating integration.
4. **Phase 3** — Publish (MCP export + ChatGPT Actions manifest).
