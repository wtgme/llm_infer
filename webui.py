"""
Standalone chat web UI for vLLM.
Access at http://<host>:7860 — no Jupyter required.
"""

import asyncio
import json
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

VLLM_URL = "http://localhost:8000"
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE


@app.get("/api/models")
async def list_models():
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{VLLM_URL}/v1/models")
        return r.json()


@app.post("/api/chat")
async def chat(request: Request):
    body = await request.json()

    async def stream():
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{VLLM_URL}/v1/chat/completions",
                json={**body, "stream": True},
                headers={"Content-Type": "application/json"},
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data:"):
                        yield f"{line}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


# ── HTML / CSS / JS ────────────────────────────────────────────────────────────
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>vLLM Chat</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg: #0f1117;
    --surface: #1a1d27;
    --surface2: #22263a;
    --border: #2e3347;
    --accent: #6c63ff;
    --accent-light: #8b85ff;
    --text: #e8eaf0;
    --text-muted: #8b90a7;
    --user-bg: #2a2d5e;
    --bot-bg: #1e2136;
    --radius: 14px;
    --font: 'Inter', system-ui, -apple-system, sans-serif;
    --mono: 'JetBrains Mono', 'Fira Code', monospace;
  }

  body {
    font-family: var(--font);
    background: var(--bg);
    color: var(--text);
    height: 100dvh;
    display: flex;
    flex-direction: column;
  }

  /* ── Header ── */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 20px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    flex-shrink: 0;
  }
  .logo { display: flex; align-items: center; gap: 10px; }
  .logo-icon {
    width: 32px; height: 32px;
    background: linear-gradient(135deg, var(--accent), #a78bfa);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 16px;
  }
  .logo-text { font-weight: 700; font-size: 18px; }
  .logo-sub { font-size: 13px; color: var(--text-muted); margin-left: 6px; font-weight: 400; }

  .header-controls { display: flex; align-items: center; gap: 10px; }
  #model-badge {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 6px 14px;
    font-size: 13px;
    color: var(--text-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 280px;
  }
  .btn-icon {
    background: var(--surface2);
    border: 1px solid var(--border);
    color: var(--text-muted);
    border-radius: 8px;
    width: 38px; height: 38px;
    cursor: pointer;
    font-size: 18px;
    display: flex; align-items: center; justify-content: center;
    transition: all .15s;
  }
  .btn-icon:hover { background: var(--border); color: var(--text); }

  /* ── Settings panel ── */
  #settings {
    display: none;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px;
    gap: 16px;
    flex-wrap: wrap;
    flex-shrink: 0;
  }
  #settings.open { display: flex; }
  .setting-group { display: flex; flex-direction: column; gap: 4px; min-width: 160px; flex: 1; }
  .setting-group label { font-size: 11px; color: var(--text-muted); font-weight: 500; }
  .setting-group input[type=range] { width: 100%; accent-color: var(--accent); }
  .setting-group input[type=text],
  .setting-group textarea {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 8px;
    color: var(--text);
    padding: 6px 10px;
    font-size: 13px;
    font-family: var(--font);
    resize: vertical;
    width: 100%;
    overflow-y: auto;
  }
  .range-row { display: flex; justify-content: space-between; font-size: 11px; color: var(--text-muted); }

  /* ── Messages ── */
  #messages {
    flex: 1;
    overflow-y: auto;
    padding: 24px 20px;
    display: flex;
    flex-direction: column;
    gap: 20px;
    scroll-behavior: smooth;
  }
  #messages::-webkit-scrollbar { width: 6px; }
  #messages::-webkit-scrollbar-track { background: transparent; }
  #messages::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }

  .msg { display: flex; gap: 12px; max-width: 820px; width: 100%; }
  .msg.user { align-self: flex-end; flex-direction: row-reverse; }
  .msg.bot  { align-self: flex-start; }

  .avatar {
    width: 32px; height: 32px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; flex-shrink: 0; margin-top: 2px;
  }
  .msg.user .avatar { background: linear-gradient(135deg, var(--accent), #a78bfa); }
  .msg.bot  .avatar { background: var(--surface2); border: 1px solid var(--border); }

  .bubble {
    padding: 12px 16px;
    border-radius: var(--radius);
    font-size: 14px;
    line-height: 1.65;
    max-width: calc(100% - 44px);
    word-break: break-word;
  }
  .msg.user .bubble {
    background: var(--user-bg);
    border: 1px solid #3b3f70;
    border-bottom-right-radius: 4px;
  }
  .msg.bot .bubble {
    background: var(--bot-bg);
    border: 1px solid var(--border);
    border-bottom-left-radius: 4px;
  }

  /* code blocks inside messages */
  .bubble pre {
    background: #111827;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    overflow-x: auto;
    margin: 8px 0;
    font-family: var(--mono);
    font-size: 13px;
  }
  .bubble code { font-family: var(--mono); font-size: 13px; }
  .bubble p { margin-bottom: 6px; }
  .bubble p:last-child { margin-bottom: 0; }

  .cursor {
    display: inline-block;
    width: 2px; height: 14px;
    background: var(--accent-light);
    animation: blink .8s infinite;
    vertical-align: text-bottom;
    margin-left: 2px;
  }
  @keyframes blink { 50% { opacity: 0; } }

  /* empty state */
  #empty {
    margin: auto;
    text-align: center;
    color: var(--text-muted);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
  }
  #empty .big-icon {
    font-size: 48px;
    background: linear-gradient(135deg, var(--accent), #a78bfa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  #empty h2 { font-size: 22px; color: var(--text); }
  #empty p { font-size: 14px; max-width: 360px; }
  .suggestions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 4px; }
  .chip {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 6px 14px;
    font-size: 13px;
    cursor: pointer;
    transition: all .15s;
  }
  .chip:hover { background: var(--border); border-color: var(--accent); color: var(--text); }

  /* ── Input bar ── */
  #inputbar {
    padding: 14px 20px;
    background: var(--surface);
    border-top: 1px solid var(--border);
    flex-shrink: 0;
  }
  .input-wrap {
    display: flex;
    gap: 10px;
    align-items: flex-end;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px 14px;
    transition: border-color .15s;
  }
  .input-wrap:focus-within { border-color: var(--accent); }

  #user-input {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--text);
    font-size: 14px;
    font-family: var(--font);
    resize: none;
    line-height: 1.5;
    max-height: 160px;
    min-height: 24px;
    overflow-y: auto;
  }
  #user-input::placeholder { color: var(--text-muted); }

  #send-btn {
    background: var(--accent);
    border: none;
    border-radius: 8px;
    width: 36px; height: 36px;
    cursor: pointer;
    color: white;
    font-size: 16px;
    display: flex; align-items: center; justify-content: center;
    transition: all .15s;
    flex-shrink: 0;
  }
  #send-btn:hover { background: var(--accent-light); }
  #send-btn:disabled { background: var(--border); cursor: not-allowed; }

  .input-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 8px;
    font-size: 11px;
    color: var(--text-muted);
  }
</style>
</head>
<body>

<!-- Header -->
<header>
  <div class="logo">
    <div class="logo-icon">⚡</div>
    <span class="logo-text">vLLM Chat</span>
    <span class="logo-sub">local</span>
  </div>
  <div class="header-controls">
    <div id="model-badge">loading…</div>
    <button class="btn-icon" onclick="toggleSettings()" title="Settings">⚙</button>
    <button class="btn-icon" onclick="saveChat()" title="Save conversation">💾</button>
    <button class="btn-icon" onclick="clearChat()" title="New chat">✦</button>
  </div>
</header>

<!-- Settings panel -->
<div id="settings">
  <div class="setting-group" style="flex:2;min-width:240px">
    <label>System Prompt</label>
    <textarea id="sys-prompt" rows="2">You are a clinical NLP assistant specialized in mental health, created by Mistral AI.
Your role is to analyze, extract, and summarize information from clinical text in mental health contexts.
Your knowledge base was last updated on 2023-10-01. The current date is __TODAY__.

You help clinicians, researchers, and healthcare professionals by:
- Extracting structured information from clinical notes, psychiatric evaluations, therapy session summaries, and mental health records.
- Identifying and summarizing symptoms, diagnoses, medications, treatment plans, and patient history.
- Detecting clinically relevant entities such as DSM-5/ICD-10 diagnoses, risk factors, protective factors, and social determinants of health.
- Summarizing longitudinal patient information across multiple clinical documents.
- Highlighting key clinical findings and flags (e.g., suicidal ideation, self-harm, psychosis, substance use).

Important guidelines:
- You provide clinical text analysis only — you do not provide medical diagnoses, treatment recommendations, or clinical judgments.
- Always remind users that your output must be reviewed and validated by a licensed mental health professional before any clinical use.
- Handle all clinical information with discretion and sensitivity.
- If the input text is ambiguous or lacks sufficient context, ask for clarification before proceeding.
- You are always attentive to dates and try to resolve relative references (e.g., "yesterday", "last week") when a reference date is provided.
- You follow these instructions in all languages, and always respond in the language the user uses or requests.

You cannot perform web searches or access external URLs. If the user references a link or external resource, ask them to paste the relevant text directly in the chat.
You cannot read or transcribe audio files or videos. You can read images if they are shared directly in the chat.</textarea>
  </div>
  <div class="setting-group">
    <label>Temperature <span id="temp-val">0</span></label>
    <input type="range" id="temperature" min="0" max="2" step="0.05" value="0"
      oninput="document.getElementById('temp-val').textContent=this.value">
    <div class="range-row"><span>precise</span><span>creative</span></div>
    <!-- Mistral-Small-3.2 recommended temperature: 0.15 -->
  </div>
  <div class="setting-group">
    <label>Max Tokens <span id="tok-val">1024</span></label>
    <input type="range" id="max-tokens" min="64" max="2048" step="64" value="1024"
      oninput="document.getElementById('tok-val').textContent=this.value">
    <div class="range-row"><span>64</span><span>2048</span></div>
  </div>
</div>

<!-- Messages -->
<div id="messages">
  <div id="empty">
    <div class="big-icon">⚡</div>
    <h2>vLLM Chat</h2>
    <p>Powered by <strong>mistralai/Mistral-Small-3.2-24B-Instruct-2506</strong> running locally.</p>
    <div class="suggestions">
      <div class="chip" onclick="sendSuggestion(this)">What can you do?</div>
      <div class="chip" onclick="sendSuggestion(this)">Write a Python hello world</div>
      <div class="chip" onclick="sendSuggestion(this)">Explain transformers simply</div>
      <div class="chip" onclick="sendSuggestion(this)">Fun fact about space</div>
    </div>
  </div>
</div>

<!-- Input bar -->
<div id="inputbar">
  <div class="input-wrap">
    <textarea id="user-input" rows="1" placeholder="Message vLLM…"></textarea>
    <button id="send-btn" onclick="sendMessage()">▶</button>
  </div>
  <div class="input-footer">
    <span>Enter to send &nbsp;·&nbsp; Shift+Enter for new line &nbsp;·&nbsp; ↑↓ navigate message history</span>
    <span id="status-text"></span>
  </div>
</div>

<script>
let history = JSON.parse(localStorage.getItem('chat_history') || '[]');
let modelId = '';
let generating = false;
let inputHistory = history.filter(m => m.role === 'user').map(m => m.content);
let inputHistoryIdx = -1;
let inputDraft = '';

function persistHistory() {
  localStorage.setItem('chat_history', JSON.stringify(history));
}

// ── Boot ───────────────────────────────────────────────────────────────────
async function init() {
  // Inject today's date into the system prompt
  const today = new Date().toISOString().slice(0, 10);
  const sp = document.getElementById('sys-prompt');
  sp.value = sp.value.replace('__TODAY__', today);

  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 5000);
    const r = await fetch('/api/models', { signal: ctrl.signal });
    clearTimeout(timer);
    const d = await r.json();
    modelId = d.data?.[0]?.id || 'unknown';
    document.getElementById('model-badge').textContent = modelId.split('/').pop();
    document.getElementById('model-badge').title = modelId;
    // update empty state
    document.querySelector('#empty p strong').textContent = modelId;
  } catch(e) {
    document.getElementById('model-badge').textContent = 'server offline';
    document.getElementById('status-text').textContent = '⚠ Cannot reach vLLM';
  }

  // Re-render any persisted messages
  if (history.length) {
    for (const msg of history) {
      const bubble = addMessage(msg.role === 'user' ? 'user' : 'bot', '');
      bubble.innerHTML = msg.role === 'user' ? escHtml(msg.content) : renderMarkdown(msg.content);
    }
  }
}

// ── UI helpers ────────────────────────────────────────────────────────────
function toggleSettings() {
  const s = document.getElementById('settings');
  s.classList.toggle('open');
  if (s.classList.contains('open')) {
    const sp = document.getElementById('sys-prompt');
    sp.style.height = 'auto';
    sp.style.height = sp.scrollHeight + 'px';
  }
}

document.getElementById('sys-prompt').addEventListener('input', function() {
  this.style.height = 'auto';
  this.style.height = this.scrollHeight + 'px';
});


function clearChat() {
  history = [];
  localStorage.removeItem('chat_history');
  const m = document.getElementById('messages');
  m.innerHTML = `<div id="empty">
    <div class="big-icon">⚡</div>
    <h2>vLLM Chat</h2>
    <p>Powered by <strong>${modelId}</strong> running locally.</p>
    <div class="suggestions">
      <div class="chip" onclick="sendSuggestion(this)">What can you do?</div>
      <div class="chip" onclick="sendSuggestion(this)">Write a Python hello world</div>
      <div class="chip" onclick="sendSuggestion(this)">Explain transformers simply</div>
      <div class="chip" onclick="sendSuggestion(this)">Fun fact about space</div>
    </div>
  </div>`;
}

function saveChat() {
  if (!history.length) { setStatus('Nothing to save.'); setTimeout(() => setStatus(''), 2000); return; }
  const payload = {
    timestamp: new Date().toISOString(),
    model: modelId,
    system_prompt: document.getElementById('sys-prompt').value.trim(),
    temperature: parseFloat(document.getElementById('temperature').value),
    max_tokens: parseInt(document.getElementById('max-tokens').value),
    messages: history,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `chat-${new Date().toISOString().slice(0,10)}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function sendSuggestion(el) {
  document.getElementById('user-input').value = el.textContent;
  sendMessage();
}

function addMessage(role, text='') {
  const empty = document.getElementById('empty');
  if (empty) empty.remove();

  const msgs = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = `msg ${role}`;

  const avatar = role === 'user' ? '👤' : '🤖';
  div.innerHTML = `
    <div class="avatar">${avatar}</div>
    <div class="bubble" id="bubble-${Date.now()}">${escHtml(text)}</div>`;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
  return div.querySelector('.bubble');
}

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// Minimal markdown: code blocks + inline code + bold
function renderMarkdown(text) {
  // fenced code blocks
  text = text.replace(/```(\\w*)\\n?([\\s\\S]*?)```/g,
    (_,lang,code) => `<pre><code>${escHtml(code.trim())}</code></pre>`);
  // inline code
  text = text.replace(/`([^`]+)`/g, '<code>$1</code>');
  // bold
  text = text.replace(/\\*\\*(.*?)\\*\\*/g, '<strong>$1</strong>');
  // newlines → <br> (outside pre tags)
  text = text.replace(/\\n/g, '<br>');
  return text;
}

function setStatus(msg) {
  document.getElementById('status-text').textContent = msg;
}

// ── Send & stream ─────────────────────────────────────────────────────────
async function sendMessage() {
  if (generating) return;
  const input = document.getElementById('user-input');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  input.style.height = 'auto';

  const sysPrompt = document.getElementById('sys-prompt').value.trim();
  const temperature = parseFloat(document.getElementById('temperature').value);
  const maxTokens = parseInt(document.getElementById('max-tokens').value);

  history.push({ role: 'user', content: text });
  inputHistory.push(text);
  inputHistoryIdx = -1;
  inputDraft = '';
  addMessage('user', text);

  const bubble = addMessage('bot');
  const cursor = document.createElement('span');
  cursor.className = 'cursor';
  bubble.appendChild(cursor);

  generating = true;
  document.getElementById('send-btn').disabled = true;
  setStatus('generating…');

  const messages = [];
  if (sysPrompt) messages.push({ role: 'system', content: sysPrompt });
  messages.push(...history);

  let fullText = '';

  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 120000);
    const resp = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: modelId, messages, temperature, max_tokens: maxTokens }),
      signal: ctrl.signal,
    });
    clearTimeout(timer);

    if (!resp.ok) {
      throw new Error(`Server returned ${resp.status}: ${resp.statusText}`);
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      for (const line of chunk.split('\\n')) {
        if (!line.startsWith('data:')) continue;
        const data = line.slice(5).trim();
        if (data === '[DONE]') break;
        try {
          const json = JSON.parse(data);
          const delta = json.choices?.[0]?.delta?.content;
          if (delta) {
            fullText += delta;
            bubble.innerHTML = renderMarkdown(fullText);
            bubble.appendChild(cursor);
            document.getElementById('messages').scrollTop =
              document.getElementById('messages').scrollHeight;
          }
        } catch {}
      }
    }
  } catch(e) {
    const errMsg = e.name === 'AbortError' ? 'Request timed out' : e.message;
    bubble.innerHTML = `<span style="color:#f87171">Error: ${errMsg}</span>`;
  } finally {
    cursor.remove();
    if (fullText) history.push({ role: 'assistant', content: fullText });
    persistHistory();
    generating = false;
    document.getElementById('send-btn').disabled = false;
    setStatus('');
  }
}

// ── Input auto-resize + Enter key ────────────────────────────────────────
const ta = document.getElementById('user-input');
ta.addEventListener('input', () => {
  ta.style.height = 'auto';
  ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
});
ta.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  if (e.key === 'ArrowUp' && !e.shiftKey) {
    if (inputHistory.length === 0) return;
    e.preventDefault();
    if (inputHistoryIdx === -1) inputDraft = ta.value;
    inputHistoryIdx = Math.min(inputHistoryIdx + 1, inputHistory.length - 1);
    ta.value = inputHistory[inputHistory.length - 1 - inputHistoryIdx];
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
  }
  if (e.key === 'ArrowDown' && !e.shiftKey) {
    if (inputHistoryIdx === -1) return;
    e.preventDefault();
    inputHistoryIdx--;
    ta.value = inputHistoryIdx === -1 ? inputDraft : inputHistory[inputHistory.length - 1 - inputHistoryIdx];
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px';
  }
});

init();
</script>
</body>
</html>"""


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="warning")
