const $ = (selector) => document.querySelector(selector);
const messages = $('#messages');
const conversation = $('#conversation');
const queryInput = $('#query');
const sendButton = $('#send-button');
const histories = { documents: [], data: [], web: [] };
let activeMode = 'documents';

function scrollToBottom() { conversation.scrollTop = conversation.scrollHeight; }
function hideWelcome() { $('#welcome').hidden = true; }

function addMessage(role, text = '') {
  hideWelcome();
  const wrapper = document.createElement('article');
  wrapper.className = `message ${role}`;
  if (role === 'assistant') {
    const label = document.createElement('div');
    label.className = 'assistant-label';
    label.textContent = 'PAPERTRAIL';
    wrapper.append(label);
  }
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  wrapper.append(bubble);
  messages.append(wrapper);
  scrollToBottom();
  return { wrapper, bubble };
}

function appendInline(parent, text) {
  const pattern = /(\*\*[^*]+?\*\*|__[^_]+?__|`[^`]+`|\[S\d+\]|\[[^\]]+\]\(https?:\/\/[^\s)]+\)|\*[^*\n]+?\*)/g;
  let cursor = 0;
  for (const match of text.matchAll(pattern)) {
    if (match.index > cursor) parent.append(document.createTextNode(text.slice(cursor, match.index)));
    const value = match[0];
    let node;
    if (value.startsWith('**') || value.startsWith('__')) {
      node = document.createElement('strong');
      node.textContent = value.slice(2, -2);
    } else if (value.startsWith('`')) {
      node = document.createElement('code');
      node.textContent = value.slice(1, -1);
    } else if (value.startsWith('[S')) {
      node = document.createElement('span');
      node.className = 'inline-citation';
      node.textContent = value.slice(1, -1);
      node.title = 'Supporting source below';
    } else if (value.startsWith('[')) {
      const link = value.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
      node = document.createElement('a');
      node.textContent = link[1];
      node.href = link[2];
      node.target = '_blank';
      node.rel = 'noopener noreferrer';
    } else {
      node = document.createElement('em');
      node.textContent = value.slice(1, -1);
    }
    parent.append(node);
    cursor = match.index + value.length;
  }
  if (cursor < text.length) parent.append(document.createTextNode(text.slice(cursor)));
}

function renderAnswer(bubble, text) {
  const fragment = document.createDocumentFragment();
  const lines = text.replace(/<br\s*\/?>/gi, '\n').replace(/\r/g, '').split('\n');
  let paragraph = [];
  let list = null;
  let codeLines = null;
  const flushParagraph = () => {
    if (!paragraph.length) return;
    const p = document.createElement('p');
    appendInline(p, paragraph.join(' '));
    fragment.append(p);
    paragraph = [];
  };
  const closeList = () => { list = null; };
  const parseCells = (line) => line.trim().replace(/^\|/, '').replace(/\|$/, '').split(/(?<!\\)\|/).map(cell => cell.trim().replace(/\\\|/g, '|'));
  const isTableRule = (line) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (line.trim().startsWith('```')) {
      flushParagraph(); closeList();
      if (codeLines) {
        const pre = document.createElement('pre');
        const code = document.createElement('code');
        code.textContent = codeLines.join('\n');
        pre.append(code); fragment.append(pre); codeLines = null;
      } else codeLines = [];
      continue;
    }
    if (codeLines) { codeLines.push(line); continue; }
    if (line.includes('|') && index + 1 < lines.length && isTableRule(lines[index + 1])) {
      flushParagraph(); closeList();
      const table = document.createElement('table');
      const head = document.createElement('thead');
      const headRow = document.createElement('tr');
      for (const cellText of parseCells(line)) {
        const cell = document.createElement('th'); appendInline(cell, cellText); headRow.append(cell);
      }
      head.append(headRow); table.append(head);
      const body = document.createElement('tbody');
      index += 2;
      while (index < lines.length && lines[index].includes('|') && lines[index].trim()) {
        const row = document.createElement('tr');
        for (const cellText of parseCells(lines[index])) {
          const cell = document.createElement('td'); appendInline(cell, cellText); row.append(cell);
        }
        body.append(row); index += 1;
      }
      index -= 1;
      table.append(body);
      const tableWrap = document.createElement('div');
      tableWrap.className = 'table-wrap';
      tableWrap.append(table); fragment.append(tableWrap);
      continue;
    }
    const bullet = line.match(/^\s*[-*+]\s+(.*)$/);
    const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (bullet || ordered) {
      flushParagraph();
      const kind = bullet ? 'ul' : 'ol';
      if (!list || list.tagName.toLowerCase() !== kind) {
        closeList(); list = document.createElement(kind); fragment.append(list);
      }
      const item = document.createElement('li');
      appendInline(item, (bullet || ordered)[1]);
      list.append(item);
      continue;
    }
    const heading = line.match(/^#{1,3}\s+(.*)$/);
    if (heading) {
      flushParagraph(); closeList();
      const h = document.createElement('h3');
      appendInline(h, heading[1]); fragment.append(h);
      continue;
    }
    if (!line.trim()) { flushParagraph(); closeList(); continue; }
    if (/^>\s?/.test(line)) {
      flushParagraph(); closeList();
      const quote = document.createElement('blockquote');
      appendInline(quote, line.replace(/^>\s?/, ''));
      fragment.append(quote);
      continue;
    }
    closeList(); paragraph.push(line.trim());
  }
  flushParagraph();
  if (codeLines) {
    const pre = document.createElement('pre');
    const code = document.createElement('code');
    code.textContent = codeLines.join('\n');
    pre.append(code); fragment.append(pre);
  }
  bubble.replaceChildren(fragment);
}

function addSources(wrapper, sources) {
  if (!sources?.length) return;
  wrapper.sources = sources;
  const list = document.createElement('div');
  list.className = 'sources';
  for (const source of sources) {
    const card = document.createElement('div');
    card.className = 'source-card';
    const tag = document.createElement('span');
    tag.className = 'source-tag';
    tag.textContent = `[${source.id}]`;
    const title = source.url ? document.createElement('a') : document.createElement('span');
    title.textContent = `${source.filename}${source.page ? ` · p. ${source.page}` : ''}`;
    if (source.url) { title.href = source.url; title.target = '_blank'; title.rel = 'noopener noreferrer'; }
    const method = document.createElement('span');
    method.className = 'source-method';
    method.textContent = source.retrieval?.join(' + ') || '';
    card.append(tag, title, method);
    list.append(card);
  }
  wrapper.append(list);
}

function addReportExport(wrapper, question, answer) {
  if (!answer || wrapper.querySelector('.save-report')) return;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'save-report';
  button.textContent = 'Save answer as report';
  button.addEventListener('click', () => {
    const refs = (wrapper.sources || []).map(source => `- [${source.id}] ${source.url ? `[${source.filename}](${source.url})` : `${source.filename}${source.page ? `, page ${source.page}` : ''}`}`).join('\n');
    const report = `# Business AI Report\n\n**Question:** ${question}\n\n## Answer\n\n${answer}${refs ? `\n\n## Sources\n\n${refs}` : ''}\n`;
    const url = URL.createObjectURL(new Blob([report], { type: 'text/markdown;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `business-ai-report-${new Date().toISOString().slice(0, 10)}.md`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  wrapper.append(button);
}

function showThinking(bubble) {
  const dots = document.createElement('span');
  dots.className = 'thinking';
  dots.innerHTML = '<i></i><i></i><i></i>';
  bubble.replaceChildren(dots);
}

async function ask(question) {
  const clean = question.trim();
  if (!clean || sendButton.disabled) return;
  const mode = activeMode;
  if (mode === 'data' && !$('#dataset-select').value) {
    $('#dataset-status').textContent = 'Upload and select a spreadsheet first.';
    $('#dataset-status').className = 'upload-status error';
    setLibraryOpen(true);
    return;
  }
  addMessage('user', clean);
  queryInput.value = '';
  queryInput.style.height = '34px';
  const assistant = addMessage('assistant');
  assistant.wrapper.querySelector('.assistant-label').textContent = 'PAPERTRAIL · THINKING';
  showThinking(assistant.bubble);
  sendButton.disabled = true;
  let answer = '';
  let receivedToken = false;
  try {
    const response = await fetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: clean, history: histories[mode].slice(-8), mode,
        dataset: mode === 'data' ? $('#dataset-select').value : null })
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const detail = body.detail;
      throw new Error(typeof detail === 'string' ? detail : detail?.errors?.map(x => x.error).join(' ') || `Request failed (${response.status})`);
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let sourcesAdded = false;
    const dispatch = (block) => {
      let event = 'message';
      const data = [];
      for (const line of block.split(/\r?\n/)) {
        if (line.startsWith('event:')) event = line.slice(6).trim();
        else if (line.startsWith('data:')) data.push(line.slice(5).trim());
      }
      if (!data.length) return;
      let payload;
      try { payload = JSON.parse(data.join('\n')); } catch { return; }
      if (event === 'sources') {
        addSources(assistant.wrapper, payload.sources);
        sourcesAdded = true;
      } else if (event === 'status') {
        assistant.wrapper.querySelector('.assistant-label').textContent = payload.message || 'PAPERTRAIL · WORKING';
        showThinking(assistant.bubble);
      } else if (event === 'usage') {
        refreshUsage().catch(() => {});
      } else if (event === 'token') {
        if (!receivedToken) assistant.bubble.replaceChildren();
        receivedToken = true;
        assistant.bubble.classList.add('streaming');
        assistant.wrapper.querySelector('.assistant-label').textContent = 'PAPERTRAIL · RESPONDING';
        answer += payload.text || '';
        renderAnswer(assistant.bubble, answer);
        scrollToBottom();
      } else if (event === 'error') {
        if (!receivedToken) assistant.bubble.replaceChildren();
        receivedToken = true;
        answer += `${answer ? '\n\n' : ''}${payload.message || 'Generation failed.'}`;
        renderAnswer(assistant.bubble, answer);
      } else if (event === 'done') {
        assistant.bubble.classList.remove('streaming');
        assistant.wrapper.querySelector('.assistant-label').textContent = 'PAPERTRAIL';
        addReportExport(assistant.wrapper, clean, answer);
      }
    };
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
      const blocks = buffer.split(/\r?\n\r?\n/);
      buffer = blocks.pop() || '';
      blocks.forEach(dispatch);
      if (done) break;
    }
    if (buffer.trim()) dispatch(buffer);
    if (!sourcesAdded) addSources(assistant.wrapper, []);
  } catch (error) {
    assistant.bubble.textContent = error.message || 'Something went wrong. Please try again.';
  } finally {
    assistant.bubble.classList.remove('streaming');
    assistant.wrapper.querySelector('.assistant-label').textContent = 'PAPERTRAIL';
    histories[mode].push({ role: 'user', content: clean });
    if (answer) histories[mode].push({ role: 'assistant', content: answer });
    addReportExport(assistant.wrapper, clean, answer);
    sendButton.disabled = false;
    queryInput.focus();
    scrollToBottom();
  }
}

$('#chat-form').addEventListener('submit', (event) => {
  event.preventDefault();
  ask(queryInput.value);
});
queryInput.addEventListener('input', () => {
  queryInput.style.height = '34px';
  queryInput.style.height = `${Math.min(queryInput.scrollHeight, 150)}px`;
});
queryInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); $('#chat-form').requestSubmit(); }
});
document.querySelectorAll('.suggestion').forEach(button => button.addEventListener('click', () => ask(button.textContent)));

const modeHints = {
  documents: 'Search your indexed PDFs',
  data: 'Local calculations; column names, sample values, and results go to Groq',
  web: 'Search current information across the web'
};
document.querySelectorAll('.mode-option').forEach(button => button.addEventListener('click', () => {
  activeMode = button.dataset.mode;
  document.querySelectorAll('.mode-option').forEach(option => {
    const selected = option === button;
    option.classList.toggle('active', selected);
    option.setAttribute('aria-pressed', String(selected));
  });
  $('#dataset-select').hidden = activeMode !== 'data';
  $('#mode-hint').textContent = modeHints[activeMode];
  queryInput.placeholder = activeMode === 'data' ? 'Ask a question about your spreadsheet…'
    : activeMode === 'web' ? 'What would you like to research?'
      : 'Ask anything about your documents…';
}));

async function refreshDocuments(documents) {
  if (!documents) {
    const response = await fetch('/api/documents');
    if (!response.ok) return;
    documents = (await response.json()).documents;
  }
  const list = $('#document-list');
  list.replaceChildren();
  $('#doc-count').textContent = documents.length;
  $('#mobile-doc-count').textContent = documents.length;
  $('#welcome-upload').hidden = documents.length > 0;
  if (!documents.length) {
    const empty = document.createElement('li');
    empty.className = 'empty-docs';
    empty.textContent = 'No documents yet';
    list.append(empty);
    return;
  }
  for (const document of documents) {
    const item = document.createElement('li');
    item.className = 'document-item';
    const icon = document.createElement('span'); icon.className = 'pdf-icon'; icon.textContent = 'PDF';
    const meta = document.createElement('div'); meta.className = 'doc-meta';
    const name = document.createElement('div'); name.className = 'doc-name'; name.textContent = document.source; name.title = document.source;
    const pages = document.createElement('div'); pages.className = 'doc-pages'; pages.textContent = `${document.chunks} indexed chunks`;
    meta.append(name, pages);
    const remove = document.createElement('button'); remove.className = 'delete-doc'; remove.type = 'button'; remove.textContent = '×'; remove.title = `Remove ${document.source}`; remove.setAttribute('aria-label', `Remove ${document.source}`);
    remove.addEventListener('click', async () => {
      if (!confirm(`Remove ${document.source} from the index?`)) return;
      remove.disabled = true;
      try {
        const response = await fetch(`/api/documents/${encodeURIComponent(document.source)}`, { method: 'DELETE' });
        if (!response.ok) throw new Error('Could not remove document.');
        const result = await response.json();
        await refreshDocuments(result.documents);
        $('#upload-status').textContent = `${document.source} removed.`;
      } catch (error) { $('#upload-status').textContent = error.message; $('#upload-status').className = 'upload-status error'; }
    });
    item.append(icon, meta, remove); list.append(item);
  }
}

async function refreshDatasets(datasets) {
  if (!datasets) {
    const response = await fetch('/api/datasets');
    if (!response.ok) return;
    datasets = (await response.json()).datasets;
  }
  const list = $('#dataset-list');
  list.className = 'document-list dataset-list';
  list.replaceChildren();
  const selector = $('#dataset-select');
  const selected = selector.value;
  selector.replaceChildren();
  const placeholder = document.createElement('option');
  placeholder.value = ''; placeholder.textContent = 'Select a spreadsheet';
  selector.append(placeholder);
  for (const dataset of datasets) {
    const option = document.createElement('option');
    option.value = dataset.filename;
    option.textContent = `${dataset.filename} (${dataset.rows.toLocaleString()} rows)`;
    selector.append(option);
    const item = document.createElement('li'); item.className = 'document-item';
    const icon = document.createElement('span'); icon.className = 'pdf-icon sheet-icon'; icon.textContent = 'XLS';
    const meta = document.createElement('div'); meta.className = 'doc-meta';
    const name = document.createElement('div'); name.className = 'doc-name'; name.textContent = dataset.filename; name.title = dataset.filename;
    const detail = document.createElement('div'); detail.className = 'doc-pages'; detail.textContent = `${dataset.rows.toLocaleString()} rows · ${dataset.columns} columns`;
    meta.append(name, detail);
    const remove = document.createElement('button'); remove.className = 'delete-doc'; remove.type = 'button'; remove.textContent = '×';
    remove.title = `Remove ${dataset.filename}`; remove.setAttribute('aria-label', `Remove ${dataset.filename}`);
    remove.addEventListener('click', async () => {
      try {
        const response = await fetch(`/api/datasets/${encodeURIComponent(dataset.filename)}`, { method: 'DELETE' });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || 'Could not remove spreadsheet.');
        await refreshDatasets(result.datasets);
      } catch (error) {
        $('#dataset-status').textContent = error.message;
        $('#dataset-status').className = 'upload-status error';
      }
    });
    item.append(icon, meta, remove); list.append(item);
  }
  if (selected && datasets.some(dataset => dataset.filename === selected)) selector.value = selected;
  if (!datasets.length) {
    const empty = document.createElement('li'); empty.className = 'empty-docs'; empty.textContent = 'No spreadsheets yet';
    list.append(empty);
  }
}

async function refreshUsage() {
  const response = await fetch('/api/usage');
  if (!response.ok) return;
  const data = await response.json();
  const format = value => Number(value || 0).toLocaleString();
  $('#usage-today').textContent = format(data.today.total_tokens);
  $('#usage-total').textContent = format(data.all_time.total_tokens);
  $('#usage-prompt').textContent = format(data.all_time.prompt_tokens);
  $('#usage-completion').textContent = format(data.all_time.completion_tokens);
  $('#usage-requests').textContent = format(data.today.requests);
  const modeNames = { documents: 'Document Q&A', data: 'Spreadsheet analysis', web: 'Web research' };
  const modes = $('#usage-modes');
  modes.replaceChildren();
  if (!data.by_mode.length) {
    const empty = document.createElement('li'); empty.className = 'usage-row'; empty.textContent = 'No calls recorded yet'; modes.append(empty);
  }
  for (const item of data.by_mode) {
    const row = document.createElement('li'); row.className = 'usage-row';
    const name = document.createElement('span'); name.textContent = modeNames[item.mode] || item.mode;
    const amount = document.createElement('strong'); amount.textContent = `${format(item.total_tokens)} tokens`;
    row.append(name, amount); modes.append(row);
  }
  const recent = $('#usage-recent');
  recent.replaceChildren();
  if (!data.recent.length) {
    const empty = document.createElement('li'); empty.className = 'usage-row'; empty.textContent = 'No calls recorded yet'; recent.append(empty);
  }
  for (const item of data.recent) {
    const row = document.createElement('li'); row.className = 'usage-row';
    const details = document.createElement('span');
    const label = document.createElement('span'); label.textContent = `${modeNames[item.mode] || item.mode} · ${item.call_type.replaceAll('_', ' ')}`;
    const time = document.createElement('small'); time.textContent = new Date(item.created_at).toLocaleString();
    details.append(label, document.createElement('br'), time);
    const amount = document.createElement('strong'); amount.textContent = `${format(item.total_tokens)} tokens`;
    row.append(details, amount); recent.append(row);
  }
}

const fileInput = $('#file-input');
const dropZone = $('#drop-zone');
const datasetInput = $('#dataset-input');
const datasetDropZone = $('#dataset-drop-zone');
$('#welcome-upload').addEventListener('click', () => fileInput.click());
const library = $('#document-library');
const libraryToggle = $('#library-toggle');
const sidebarBackdrop = $('#sidebar-backdrop');
function setLibraryOpen(open) {
  library.classList.toggle('open', open);
  sidebarBackdrop.classList.toggle('open', open);
  libraryToggle.setAttribute('aria-expanded', String(open));
}
libraryToggle.addEventListener('click', () => setLibraryOpen(!library.classList.contains('open')));
sidebarBackdrop.addEventListener('click', () => setLibraryOpen(false));
document.addEventListener('keydown', event => { if (event.key === 'Escape') setLibraryOpen(false); });
async function uploadFiles(files) {
  if (!files?.length) return;
  const status = $('#upload-status');
  status.className = 'upload-status';
  status.textContent = `Indexing ${files.length} PDF${files.length === 1 ? '' : 's'}… This can take a little while.`;
  const data = new FormData();
  for (const file of files) data.append('files', file);
  try {
    const response = await fetch('/api/documents', { method: 'POST', body: data });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail?.errors?.map(x => `${x.filename}: ${x.error}`).join(' ') || result.detail || 'Upload failed.');
    await refreshDocuments(result.documents);
    const failed = result.errors?.length || 0;
    status.textContent = `${result.ingested.length} document${result.ingested.length === 1 ? '' : 's'} indexed${failed ? `; ${failed} could not be processed` : ''}.`;
    if (failed) status.className = 'upload-status error';
  } catch (error) {
    status.textContent = error.message;
    status.className = 'upload-status error';
  } finally { fileInput.value = ''; }
}
fileInput.addEventListener('change', () => { setLibraryOpen(false); uploadFiles(fileInput.files); });
for (const eventName of ['dragenter', 'dragover']) dropZone.addEventListener(eventName, event => { event.preventDefault(); dropZone.classList.add('dragging'); });
for (const eventName of ['dragleave', 'drop']) dropZone.addEventListener(eventName, event => { event.preventDefault(); dropZone.classList.remove('dragging'); });
dropZone.addEventListener('drop', event => uploadFiles([...event.dataTransfer.files].filter(file => file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf'))));
async function uploadDatasets(files) {
  if (!files?.length) return;
  const status = $('#dataset-status');
  status.className = 'upload-status';
  status.textContent = `Reading ${files.length} spreadsheet${files.length === 1 ? '' : 's'} locally…`;
  const form = new FormData();
  for (const file of files) form.append('files', file);
  try {
    const response = await fetch('/api/datasets', { method: 'POST', body: form });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail?.errors?.map(item => `${item.filename}: ${item.error}`).join(' ') || result.detail || 'Upload failed.');
    await refreshDatasets(result.datasets);
    status.textContent = `${result.saved.length} spreadsheet${result.saved.length === 1 ? '' : 's'} ready to analyze.`;
    if (result.saved.length === 1) $('#dataset-select').value = result.saved[0].filename;
  } catch (error) {
    status.textContent = error.message;
    status.className = 'upload-status error';
  } finally { datasetInput.value = ''; }
}
datasetInput.addEventListener('change', () => { setLibraryOpen(false); uploadDatasets(datasetInput.files); });
for (const eventName of ['dragenter', 'dragover']) datasetDropZone.addEventListener(eventName, event => { event.preventDefault(); datasetDropZone.classList.add('dragging'); });
for (const eventName of ['dragleave', 'drop']) datasetDropZone.addEventListener(eventName, event => { event.preventDefault(); datasetDropZone.classList.remove('dragging'); });
datasetDropZone.addEventListener('drop', event => uploadDatasets([...event.dataTransfer.files].filter(file => /\.(csv|xlsx)$/i.test(file.name))));
refreshDocuments().catch(() => {});
refreshDatasets().catch(() => {});
refreshUsage().catch(() => {});
$('#usage-open').addEventListener('click', () => $('#usage-dialog').showModal());
$('#usage-close').addEventListener('click', () => $('#usage-dialog').close());
$('#usage-dialog').addEventListener('click', event => {
  if (event.target === $('#usage-dialog')) $('#usage-dialog').close();
});
