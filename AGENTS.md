# AGENTS.md — maintenance guide · LLM Chat (single-html-chat)

This document explains the design, invariants and verification recipes of this project so
that any agent can understand, fix or extend it safely. Read it before editing `index.html`.

## 1. Project constraints (user-imposed, do not violate)

- **Single file, zero dependencies, offline**: `index.html` must stay self-contained and work
  from `file://` with no network. No CDN links, no build step, no npm, no external fonts.
- **Never test chat completions against the user's real LLM service.** The user tests chat
  himself. Model-list fetching (`GET /models`) may be tested against a local mock server.
- **Report progress incrementally** during multi-step tasks (user ruling, 2026-12-08).
- **Encoding**: all files UTF-8, no BOM. Code comments in English (user ruling, 2026-12-25).
  UI strings bilingual through the `I18N` dict only.

## 2. File map

| File | Role |
|---|---|
| `index.html` | The entire app (~1700 lines). Contains two extremely long lines: inlined `katex.min.js` and inlined `katex.min.css` (base64 woff2 fonts). **Do not reformat/minify around them.** |
| `cors_proxy.py` | Local CORS relay adding `Access-Control-Allow-Origin: *`. Pure ASCII source, UTF-8. |
| `cors_proxy_example.bat` | **User-owned** 2-line launcher (absolute venv python path, port 18101, backend `http://127.0.0.1:18202`). Do not "fix" the hardcoded paths unless asked. |
| `README.md` | Bilingual user documentation (English first). |
| `AGENTS.md` | This file. |
| `docs/*.png` | README showcase screenshots (1520×1275, dark theme); displayed at width 640 in the README. |

Legacy sibling `D:\AI_Projects\html-chat\` is an older revision — do not edit it unless asked.

## 3. Architecture of index.html

### 3.1 CSS (lines ~1–270)
Theme variables live in `html[data-theme="dark"]` / `html[data-theme="light"]` blocks
(`--bg --panel --panel2 --border --text --muted --accent --user-bubble --danger --hl-*` …).
All component styles reference the variables; add themes/accents there only.
`color-scheme` is set per theme so native controls match.

### 3.2 HTML shell (~270–430)
`#sidebar` (conversation list) / `#main` (`#topbar`, `#content` with `#empty-state` +
`#msg-scroll`, `#composer`) / settings modal `#settings-overlay` / `#lightbox` /
`#toast-wrap` / hidden file inputs. Static translatable nodes carry `data-i18n` or
`data-i18n-title` attributes consumed by `applyLang()`.

### 3.3 JS state model
- `LS_KEY = 'llmchat.v1'`; whole `state` serialized to localStorage on every mutation (`save()`),
  with a one-shot quota warning toast on failure.
- `state.settings`: `{baseUrl, apiKey, stream, reasoningParam, maxTokens, defaultModel,
  defaultEffort, theme, lang}`. `theme:null` = follow system; `lang:null` = auto-detect.
- `state.models[]`: `{id, contextLength, vision}`.
- `state.conversations[]`: `{id, title, createdAt, updatedAt, model, effort, messages[]}`.
- `messages[]`: `{id, role, content, images[], reasoning, ts, error, model, stats?}` where
  `stats = {tok, sec, speed}` (generation speed of that reply, thinking tokens included).
- `runtime` (not persisted): `{streaming, streamingMsgId, controller, pendingImages[], editingMsgId}`.
- **`normalizeConv()` is the schema gate for load AND import/export**: it whitelists every
  field. Any new field on conversations/messages MUST be added there or it silently disappears
  on import.

### 3.4 i18n
`I18N = {zh:{…}, en:{…}}`; `T(key, params?)` resolves placeholders like `{n}`.
`curLang()`: persisted `settings.lang` wins, else `navigator.language` starting with `zh` → zh,
else en. `applyLang()` rewrites `[data-i18n]` / `[data-i18n-title]` nodes and re-renders dynamic
parts. New UI strings: add the key to BOTH dicts and use `T('key')`; for static markup add the
data attribute. A few legacy inline literals remain (e.g. `（图片）` fallback) — prefer `T()` for new code.

### 3.5 Render pipeline
`renderAll()` → `renderSidebar()` + `renderTopbar()` + (`renderComposer()` + `renderMessages()`).
`renderMessageEl(m, conv)` builds one `.msg` node: header (role, time, hover actions
edit/delete/regenerate), on-demand `details.reasoning` (thinking), image thumbs, bubble
(user = plain text, assistant = `renderMarkdown`), edit-box when `runtime.editingMsgId`,
and the `.msg-stats` line when `m.stats` exists.
`updateMessageDom(m, noHl)` performs in-place updates during streaming: it creates the
reasoning `<details>` on demand (inserted **before** the bubble) and maintains the live
`.msg-stats` line; it never touches anything after `runtime.streaming` turns false (guard).

### 3.6 Streaming & throttle (the freeze fix)
`sendUserMessage()` → `runAssistant(conv)`:
- body = `{model, messages, stream}` + reasoning param (only when effort != `off`) + `max_tokens` (if set);
- `postChat()` retries once with `/v1` prefix on 404;
- `readSSE()` parses `data:` lines, accumulates `delta.content` and `delta.reasoning_content|reasoning`,
  stamps `aMsg._t0` (first delta) / `aMsg._tLast` (last delta) for speed stats, and calls
  `scheduleStreamUpdate(aMsg)`;
- `scheduleStreamUpdate` coalesces DOM updates to ~120 ms and renders **without** highlighting
  (`noHl=true`) while streaming;
- `finally`: sets `streaming=false`, **`clearTimeout(_suTimer)` BEFORE the final `renderAll()`**,
  computes `m.stats = {tok, sec, speed}` from `estTokens(content)+estTokens(reasoning)` over
  `(_tLast-_t0)/1000`, deletes the temp stamps, then `renderAll()` (highlighted, stats line, collapsed reasoning).

### 3.7 Markdown / math / highlight pipeline — `renderMarkdown(src, noHl)`
Order matters:
1. Extract fenced code blocks → `\u0000B<n>\u0000` placeholders; inline code → `\u0000I<n>\u0000`;
   math (`$$…$$`, `\[…\]`, `\(…\)`, `$…$` with currency guards) → `\u0000M<n>\u0000`.
   **All extraction happens BEFORE `escapeHtml`.**
2. `escapeHtml`, then line-based block parsing (headings, hr, blockquote, pipe tables,
   lists, paragraphs). `isBlockStart()` must recognize all three placeholder forms.
3. `inlineMd()` for links/bold/italic/strike per line.
4. Restore: inline code → `<code>`; block placeholders → `codeBlockHtml(b, noHl)`;
   math placeholders → `mathHtml()` (`katex.renderToString`, `throwOnError:false`,
   falls back to `<code>` on failure).
Highlighting (`HL_LANGS` built via `mkL(...)`, one combined regex per language via
`hlRegexFor`, token scan in `highlightCode`) only runs when `noHl` is false.

### 3.8 Stick-to-bottom scrolling
Two independent mechanisms:
- page: `nearBottom()` (<120 px) / `scrollBottom(force)`;
- reasoning box: `bindReasoningStick(det)` tracks `__stick` (user scrolled up > 24 px pauses),
  `stickReasoningBottom(det)` re-applies it. **Must be called after the node is attached to the
  document** (setting `scrollTop` on a detached node is a no-op) — hence the call site inside
  `renderMessages()` after `appendChild`.

### 3.9 Settings modal & model detection
Live-binding inputs write straight into `state.settings` + `save()`.
`tryModelsFetch(base)` tries `base+'/models'` and (when base has no `/vN` suffix)
`base+'/v1/models'`, adopting the working base into `settings.baseUrl` (`usedBase`).
`probeContexts()` scans `/models/{id}` responses for known context-length keys (4 s abort per
request); missing values stay manual. Model rows editor mutates `state.models` in place.

### 3.10 Export / import
`buildExportPayload()` → `{app:'llm-chat-html', version:1, exportedAt, settings, models,
conversations, activeId}` as JSON download. `importPayload(obj)` validates, re-normalizes via
`normalizeConv`, applies theme and re-renders. `wipeAll()` clears the LS key and resets state.

## 4. cors_proxy.py design
- `FWD_BASE = scheme://netloc` of the backend; **the path comes from the browser request**, so a
  backend URL pasted with or without `/v1` both work (path mirroring). `BASE_SUFFIX` only feeds
  the startup hint line.
- `HTTP/1.0` + no `Content-Length` → body bounded by connection close → browsers stream SSE
  incrementally through the relay.
- `sys.stdout/stderr.reconfigure(errors='replace')` prevents `UnicodeEncodeError` crashes on
  ASCII-locale hosts when any non-ASCII reaches stdout; the banner is pure English/ASCII anyway.
- Handles preflight `OPTIONS` (204 + CORS headers) and forwards `Content-Type/Authorization/Accept`.

## 5. Past bugs — do not regress these

1. **Highlight overwritten after stream end**: the last throttled update fired *after* the final
   highlighted `renderAll()` and clobbered it with the no-highlight version (user saw "no
   highlight until switching conversations"). Fix = clear `_suTimer` in `finally` before
   `renderAll()` **and** guard the timer callback with `if(runtime.streaming)`.
2. **`normalizeConv` field dropping**: new message fields vanish on import unless whitelisted there.
3. **Placeholder discipline**: adding a block-level construct requires updating extraction,
   `isBlockStart()` and the line loop together, or blocks leak as literal text / break parsing.
4. **Math currency false positives**: `$5 and $10` must stay literal — keep the edge-space and
   digit-after-closing-`$` guards in the `$…$` extractor.
5. **CSS swallow bug**: one unterminated attribute selector (`input[type=checkbox{`) silently
   killed every following rule. If styles "disappear", compare
   `document.styleSheets[0].cssRules.length` with source order before hunting elsewhere.
6. **Reasoning stick on detached node**: binding before `appendChild` made `scrollTop` a no-op;
   stick logic must run post-attachment.
7. **bat encoding**: cmd parses `.bat` files in the OEM code page; a UTF-8 bat breaks on Chinese
   Windows (mojibake eats line endings). GBK bat + `chcp 936` is the safe combo; keep bat
   *command* lines ASCII. `cors_proxy_example.bat` is ASCII by user design.
8. **usedBase mis-detection**: `u.endsWith('/v1/models')` wrongly matched bases already ending in
   `/v1`; the comparison is exact (`u === base+'/v1/models'`).

## 6. Verification recipes (what has actually been used)

- **JS syntax**: extract the last `<script>…</script>` block to a temp `.js`, run `node --check`.
- **Logic/timing tests without a browser**: node harness that `eval()`s the extracted script with
  DOM stubs (`fakeEl()` objects, `localStorage`, `Option`, `matchMedia:undefined`) plus a stubbed
  `global.fetch` returning a `ReadableStream` SSE `Response`; then assert on `state`/messages.
  Examples of the pattern: throttle counting (151 deltas → 1 DOM update), stats computation
  (`tok` = CJK + ceil(ascii/4)), timer-clobber race cases.
- **Browser smoke**: `browser_exec` may refuse `file://` and `127.0.0.1` URLs (private-address
  guard). When blocked, fall back to the node harness. Mock-server pattern: implement only
  `GET /v1/models` (+ optional per-model detail); make `POST /chat/completions` return 500 on
  purpose so any accidental chat call is visible.
- **Encoding audit**: strict UTF-8 decode of every file; for bats check `chcp` presence and that
  command lines are ASCII; for py check compile + non-ASCII stdout safety.
- **Never** point tests at the user's real endpoints for chat completions.

## 7. Change recipes

- **Add a UI string**: keys into `I18N.zh` + `I18N.en`, call `T('key')`; static markup gets
  `data-i18n` / `data-i18n-title`.
- **Add a highlight language**: one `HL_LANGS` entry built by `mkL(...)`; aliases point at the
  same const (e.g. `select:_SQL`).
- **Add a setting field**: `defaultState().settings` + input binding in `bindEvents`/`openSettings`;
  export picks it up automatically (whole `settings` object).
- **Add a conversation/message field**: extend `normalizeConv()` mapping **and** the renderer;
  export/import then carry it.
- **Change theme colors**: only the `html[data-theme=…]` variable blocks.
- **Add a block-level markdown construct**: extractor + placeholder + `isBlockStart()` + line-loop
  branch + restore pass (see §3.7 order).

## 8. Known limitations

- Token counts are heuristic (`estTokens`: 1 CJK char ≈ 1 token, else 4 chars ≈ 1 token); speed
  stats exist only for streaming replies (non-stream has no measurable generation window).
- Markdown renderer is minimal: no nested blockquotes, no inline HTML, tables are pipe-only.
- Highlighter is regex token-scanning, not a real lexer: deeply nested or pathological syntax can
  mis-color individual tokens (cosmetic only).
- SSE parser assumes single-line `data:` framing; servers emitting multi-line data payloads or
  usage-only final chunks behave differently.
- localStorage quota (~5 MB) is consumed by base64 images; the app warns and recommends exporting.
- `file://` origin is `null`, so CORS-unaware services need `cors_proxy.py` as relay.
