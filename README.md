# LLM Chat — offline, single-file chat frontend for OpenAI-compatible APIs

A zero-dependency, single `index.html` chat client for any OpenAI-compatible service. It runs
fully offline (double-click, `file://` protocol), stores everything in the browser's
localStorage, and can export/import one JSON file to restore settings and all conversations on
any browser or machine.

## Features

- **Chat**: streaming (SSE) replies, real-time chain-of-thought display with stick-to-bottom
  scrolling (scroll up pauses, scroll back resumes), built-in minimal Markdown renderer,
  offline KaTeX math rendering (`$…$`, `$$…$$`, `\(…\)`, `\[…\]`), code blocks with copy button
  and lightweight syntax highlighting (python/js/ts/c/cpp/java/c#/go/rust/sql/shell/json/yaml/css/html/xml…).
- **Performance**: streaming DOM updates are throttled (~120 ms coalescing) and highlighting is
  deferred to the end of each reply, so long code blocks never freeze the page.
- **Conversations**: left sidebar list (hide/show with ☰), rename by double-click, delete whole
  conversation; **every** past message (user and assistant) can be edited ✏️ and deleted 🗑;
  last assistant reply can be regenerated ↻.
- **Per-reply stats**: under each assistant reply, `≈ tok/s · tokens · seconds` generation speed
  (thinking tokens included in the numerator; hover for the estimation rule; live during streaming).
- **Images**: attach via button / paste / drag-drop; gated per model by a "vision" checkbox in
  settings; sent as base64 data URLs.
- **Model & effort selectors beside the input**: model list fetched from the service (editable),
  reasoning effort `off / low / medium / high / xhigh / max / ultra` (sent as `reasoning_effort`,
  configurable parameter name; nothing sent when `off`).
- **Settings**: Base URL, optional API key (empty = no auth), test connection, fetch model list,
  deep-probe context length (editable manually), streaming toggle, max tokens, per-model
  context/vision fields, defaults for new chats.
- **Backup**: one-click JSON export / import (settings + models + all conversations + theme);
  wipe-all option.
- **Appearance**: light/dark theme toggle (follows system until manually set); **Chinese/English
  UI** auto-detected from system language, switchable at any time and persisted.
- **CORS relay**: `cors_proxy.py` / `cors_proxy_example.bat` add `Access-Control-Allow-Origin: *` for
  services that don't allow cross-origin browser calls.

## Screenshots

Dark theme · English UI, all captured from the running app:

<img src="docs/screenshot-math-code.png" width="640" alt="Chat reply with KaTeX math, syntax-highlighted Python code and collapsible thinking panel">
<br><em>Chat reply: offline KaTeX math, syntax-highlighted code blocks, collapsible thinking panel.</em>

<img src="docs/screenshot-vision.png" width="640" alt="Vision chat: user-attached image described by the model, with a markdown table">
<br><em>Vision: an attached image is sent to the model and described (markdown table inside the reply).</em>

<img src="docs/screenshot-settings.png" width="640" alt="Settings modal: connection, request options, model management, data backup">
<br><em>Settings: connection, request options, per-model management and data backup.</em>

## Quick start

1. Open `index.html` in a browser → ⚙️ Settings (top right).
2. Fill **Base URL** (OpenAI-compatible address, usually ending in `/v1`, e.g.
   `http://192.168.1.10:8000/v1`; a missing `/v1` is auto-retried).
3. API key optional (empty = no auth header sent).
4. **Test connection** / **Fetch model list**; optional "deep-probe context length" fills
   context fields where the service exposes them (fill manually otherwise).
5. Tick **vision** for models that accept images.
6. Pick model + reasoning effort beside the input box; Enter sends, Shift+Enter newline.

## Running (with CORS explained)

1. **Open the app** — double-click `index.html` (`file://` works), or serve the folder over HTTP.
2. **Pick a connection mode** — open ⚙️ Settings:
   - **Mode A · service allows browser cross-origin** → type the service Base URL directly
     (e.g. `http://192.168.1.10:8000/v1`). Done.
   - **Mode B · service does not allow it** (common for locally-run inference servers) → use the
     bundled relay below, or one of the alternatives in step 5.
3. **Why CORS decides this** — the browser only exposes a response to page JavaScript when the
   response carries an `Access-Control-Allow-Origin` header matching the page origin. A page
   opened from `file://` has origin `null`, so a server that sends no ACAO header (or a fixed
   whitelist) is blocked by the browser even though the request reached it. The page cannot lift
   this restriction itself; a relay or same-origin hosting can.
4. **Mode B via the relay**:
   1. Edit `cors_proxy_example.bat` (python path, listen port, backend URL), or run
      `python cors_proxy.py <listen_port> <backend_url>` — the backend URL works with or without `/v1`.
   2. The console prints two lines: `proxy: http://127.0.0.1:<port>  ->  <backend>` and
      `html settings Base URL:  http://127.0.0.1:<port><path-mirror>`.
   3. Copy that Base URL into Settings → **Test connection** → **Fetch model list**.
   4. Keep the console window open while chatting; closing it stops the relay.
5. **Mode B alternatives** — host `index.html` from the same origin as the service (no
   cross-origin at all), or launch a dedicated dev browser instance with `--disable-web-security`
   (not recommended for daily use).
6. **Check whether your service already allows CORS** — `curl -sI -X OPTIONS <base>/models` should
   list `access-control-allow-origin`, or simply press **Test connection** in Settings: a green
   "✓" means Mode A works.

## Files

- `index.html` — the whole app (single file, zero dependencies).
- `cors_proxy.py` — local CORS relay (pure stdlib Python).
- `cors_proxy_example.bat` — one-click launcher for the relay (user-customized paths).
- `AGENTS.md` — architecture, invariants and verification recipes for maintainers/agents.

## Notes

- **CORS**: the page talks to the service directly from the browser, so the service must send
  `Access-Control-Allow-Origin: *` (or allow the page origin). If fetching the model list fails
  with a network error, check this first; otherwise host this file next to the service or use
  the relay proxy.
- **Storage**: data lives in localStorage (quota ~5 MB; base64 images count against it). Export
  regularly; the JSON backup restores anywhere.
- **Reasoning effort** is attached under the parameter name from settings (default
  `reasoning_effort`); rename it there if your service uses another field.
- **Token/speed stats are estimates** (≈1 token per CJK char, ≈1 token per 4 other chars) and only
  measured for streaming replies.
- **Testing policy**: chat completions were intentionally never tested against a real service
  (the user tests chat himself); all other paths were verified with a local mock.

---

# 中文说明

零依赖的单文件 `index.html` 聊天前端，适配任何 OpenAI Compatible 服务。完全离线可用
（双击、`file://` 协议即可），数据保存在浏览器 localStorage；「导出」生成一个 JSON 备份，
可在任何浏览器/机器上「导入」恢复设置与全部对话。

## 功能

- **对话**：流式输出（SSE）；思考过程（reasoning）实时显示并自动粘底滚动（手动上滚暂停、
  回底恢复）；内置极简 Markdown 渲染；离线 KaTeX 公式渲染（`$…$`、`$$…$$`、`\(…\)`、`\[…\]`）；
  代码块带复制按钮与轻量语法高亮（python/js/ts/c/cpp/java/c#/go/rust/sql/shell/json/yaml/css/html/xml 等）。
- **性能**：流式 DOM 更新限频合并（约 120ms），高亮延迟到每段回复结束后一次渲染——
  正文生成大段代码也不会卡死页面。
- **对话管理**：左侧对话列表（☰ 隐藏/显示）、双击重命名、🗑 删除整个对话；
  **任何**历史消息（用户与助手双方）可 ✏️ 编辑、🗑 删除；最后一条助手回复可 ↻ 重新生成。
- **每段回复统计**：助手回复下方显示 `≈ tok/s · 总 token · 时长` 生成速度
  （思考 token 计入分子；悬停可见估算口径；流式进行中实时刷新）。
- **图片**：按钮 / 粘贴 / 拖拽附图；按模型在设置里勾选「支持图片」门控；以 base64 data URL 发送。
- **输入框旁选择器**：模型列表从服务拉取（可编辑）；推理强度
  `off / low / medium / high / xhigh / max / ultra`（以 `reasoning_effort` 发送，参数名可改；选 off 不发送）。
- **设置**：Base URL、API Key（可留空 = 无认证）、测试连接、拉取模型列表、深度探测上下文长度
  （也可手动填）、流式开关、max tokens、逐模型上下文/图片字段、新对话默认值。
- **备份**：一键导出/导入 JSON（设置 + 模型 + 全部对话 + 主题）；另有「清空所有数据」。
- **外观**：亮/暗主题切换（未手动选择时跟随系统）；**中英文界面**按系统语言自动检测、
  随时切换并持久化。
- **CORS 中转**：服务不允许跨域时，用 `cors_proxy.py` / `cors_proxy_example.bat` 补
  `Access-Control-Allow-Origin: *` 头。

## 效果展示

暗色主题 · 英文界面，均为实跑截图：

<img src="docs/screenshot-math-code.png" width="640" alt="对话回复：KaTeX 公式、语法高亮代码块、可折叠思考过程">
<br><em>对话回复：离线 KaTeX 公式、语法高亮代码块、可折叠思考过程。</em>

<img src="docs/screenshot-vision.png" width="640" alt="视觉对话：用户附图由模型描述，回复内含 markdown 表格">
<br><em>视觉：用户附图发送给模型并得到描述（回复内含 markdown 表格）。</em>

<img src="docs/screenshot-settings.png" width="640" alt="设置弹窗：连接、请求选项、模型管理、数据备份">
<br><em>设置：连接、请求选项、逐模型管理、数据备份。</em>

## 快速上手

1. 浏览器打开 `index.html` → 右上角 ⚙️ 设置。
2. 填 **Base URL**（OpenAI Compatible 地址，通常以 `/v1` 结尾，如 `http://192.168.1.10:8000/v1`；
   不带 `/v1` 会自动重试）。
3. API Key 可留空（留空 = 不发认证头）。
4. 「测试连接」/「拉取模型列表」；可选「深度探测上下文长度」（服务不返回时手动填）。
5. 给支持图片的模型勾选「支持图片」。
6. 输入框旁选模型与推理强度；Enter 发送、Shift+Enter 换行。

## 运行步骤（含 CORS 说明）

1. **打开应用** —— 双击 `index.html`（`file://` 即可），或用 HTTP 托管该目录。
2. **选择连接模式** —— 打开 ⚙️ 设置：
   - **模式 A · 服务允许浏览器跨域** → 直接填服务 Base URL（如 `http://192.168.1.10:8000/v1`），完成。
   - **模式 B · 服务不允许**（本地自启推理服务常见）→ 用下面的中转代理，或第 5 步的替代方案。
3. **为什么 CORS 决定模式** —— 浏览器只有在响应带 `Access-Control-Allow-Origin` 头且与页面来源
   匹配时，才把响应交给页面 JS。`file://` 打开的页面来源是 `null`，服务若不发 ACAO 头（或固定
   白名单），请求虽已到达服务、响应仍会被浏览器拦截；页面自身无法解除该限制，只能靠中转或同源托管。
4. **模式 B 走中转**：
   1. 编辑 `cors_proxy_example.bat`（python 路径、监听端口、后端地址），或命令行
      `python cors_proxy.py <监听端口> <后端地址>`——后端地址带不带 `/v1` 都行。
   2. 控制台打印两行：`proxy: http://127.0.0.1:<端口>  ->  <后端>` 与
      `html settings Base URL:  http://127.0.0.1:<端口><路径镜像>`。
   3. 把该 Base URL 抄进设置 → 「测试连接」→「拉取模型列表」。
   4. 聊天期间保持控制台窗口开着；关窗即停代理。
5. **模式 B 替代方案** —— 把 `index.html` 放到与服务同源的地址下托管（完全无跨域），或用
   `--disable-web-security` 起一个专用开发浏览器实例（不建议日常使用）。
6. **怎么确认服务是否已允许 CORS** —— `curl -sI -X OPTIONS <base>/models` 应列出
   `access-control-allow-origin`；或直接在设置里点「测试连接」，出现绿色「✓」即模式 A 可用。

## 文件

- `index.html` —— 整个应用（单文件、零依赖）。
- `cors_proxy.py` —— 本地 CORS 中转（纯 Python 标准库）。
- `cors_proxy_example.bat` —— 中转的一键启动器（路径为用户自定义）。
- `AGENTS.md` —— 面向维护者/agent 的架构、不变量与验证方法。

## 注意

- **CORS**：页面由浏览器直连服务，服务需返回 `Access-Control-Allow-Origin: *`（或允许页面来源）。
  「拉取模型列表」报网络错误时优先检查此项；否则把本文件放到与服务同源处，或使用中转代理。
- **存储**：数据在 localStorage（配额约 5MB，base64 图片计入）。请定期导出；备份可在任何机器恢复。
- **推理强度**以设置中的「参数名」字段附加到请求体（默认 `reasoning_effort`）；服务用别的字段名时在那里改。
- **token/速度统计为估算值**（中日韩字符约 1 字 1 token，其余约 4 字符 1 token），且仅对流式回复测量。
- **测试约定**：聊天请求从未对真实服务测试过（聊天由用户本人测试）；其余路径均以本地 mock 验证。
