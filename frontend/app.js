const uploadBtn = document.getElementById('uploadBtn');
const syncDriveBtn = document.getElementById('syncDriveBtn');
const fileInput = document.getElementById('fileInput');
const uploadStatus = document.getElementById('uploadStatus');

const sendBtn = document.getElementById('sendBtn');
const chatInput = document.getElementById('chatInput');
const chatLog = document.getElementById('chatLog');
const sessionId = document.getElementById('sessionId');

const reportBtn = document.getElementById('reportBtn');
const reportSections = document.getElementById('reportSections');
const reportStatus = document.getElementById('reportStatus');

uploadBtn.addEventListener('click', async () => {
  const files = fileInput.files;
  if (!files.length) {
    uploadStatus.textContent = 'No files selected.';
    return;
  }
  const form = new FormData();
  for (const file of files) form.append('files', file);
  uploadStatus.textContent = 'Uploading...';
  const res = await fetch('/ingest/upload', { method: 'POST', body: form });
  const data = await res.json();
  uploadStatus.textContent = `Uploaded: ${data.ingested}`;
});

syncDriveBtn.addEventListener('click', async () => {
  uploadStatus.textContent = 'Syncing Drive...';
  const res = await fetch('/ingest/drive', { method: 'POST' });
  const data = await res.json();
  uploadStatus.textContent = `Drive files ingested: ${data.ingested}`;
});

function appendLine(text) {
  const div = document.createElement('div');
  div.textContent = text;
  chatLog.appendChild(div);
}

sendBtn.addEventListener('click', async () => {
  const msg = chatInput.value.trim();
  if (!msg) return;
  const payload = { session_id: sessionId.value.trim() || 'demo-session', message: msg };
  appendLine(`User: ${msg}`);
  chatInput.value = '';
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}: ${res.statusText}`);
    }
    const data = await res.json();
    appendLine(`Assistant: ${data.answer}`);
    if (data.citations && data.citations.length) {
      appendLine('Citations:');
      for (const c of data.citations) {
        const item = document.createElement('div');
        item.textContent = `- ${c.doc_name} :: ${c.chunk_id} `;
        if (c.drive_link) {
          const link = document.createElement('a');
          link.href = c.drive_link;
          link.target = '_blank';
          link.rel = 'noopener';
          link.textContent = '[Drive file]';
          item.appendChild(link);
        }
        chatLog.appendChild(item);
      }
    }
    appendLine(' ');
  } catch (error) {
    appendLine(`Error: ${error.message}`);
    appendLine(' ');
  }
});

reportBtn.addEventListener('click', async () => {
  const sections = reportSections.value.split(',').map(s => s.trim()).filter(Boolean);
  if (!sections.length) return;
  reportStatus.textContent = 'Generating report...';
  const payload = { session_id: sessionId.value.trim() || 'demo-session', sections };
  try {
    const res = await fetch('/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}: ${res.statusText}`);
    }
    const data = await res.json();
    reportStatus.innerHTML = `Report ready: <a href="${data.download_url}">Download PDF</a>`;
  } catch (error) {
    reportStatus.textContent = `Error: ${error.message}`;
  }
});
