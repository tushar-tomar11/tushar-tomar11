let styleProfile = null;

const statusEl = document.getElementById('status');
const resultEl = document.getElementById('result');

function setStatus(text) {
  statusEl.textContent = text;
}

async function getActiveTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  return tabs[0];
}

async function checkBackend() {
  try {
    const response = await fetch('http://localhost:8000/health');
    const data = await response.json();
    setStatus(`Backend connected (${data.mode} mode, ${data.model})`);
  } catch (_error) {
    setStatus('Backend unavailable. Start FastAPI on http://localhost:8000');
  }
}

async function analyze() {
  setStatus('Extracting posts from page...');
  const tab = await getActiveTab();

  const extraction = await chrome.tabs.sendMessage(tab.id, {
    type: 'EXTRACT_POSTS',
    limit: 15
  });

  if (!extraction?.posts?.length) {
    throw new Error('No post text found. Open a profile posts/feed page and try again.');
  }

  setStatus(`Found ${extraction.count} posts. Analyzing style...`);

  const response = await chrome.runtime.sendMessage({
    type: 'ANALYZE_STYLE',
    posts: extraction.posts
  });

  if (!response.ok) throw new Error(response.error || 'Style analysis failed');

  styleProfile = response.data.style_profile;
  resultEl.textContent = JSON.stringify(styleProfile, null, 2);
  setStatus('Style analysis ready. Enter topic and generate.');
}

async function generate() {
  if (!styleProfile) throw new Error('Analyze style first.');

  const topic = document.getElementById('topic').value.trim();
  const tone = document.getElementById('tone').value;
  const length = document.getElementById('length').value;

  if (!topic) throw new Error('Please enter a topic.');

  setStatus('Generating post draft...');

  const response = await chrome.runtime.sendMessage({
    type: 'GENERATE_POST',
    payload: { topic, tone, length, style_profile: styleProfile }
  });

  if (!response.ok) throw new Error(response.error || 'Generation failed');

  resultEl.textContent = response.data.post;
  setStatus('Done. Review and copy.');
}

document.getElementById('analyzeBtn').addEventListener('click', async () => {
  try {
    await analyze();
  } catch (err) {
    setStatus(`Error: ${err.message}`);
  }
});

document.getElementById('generateBtn').addEventListener('click', async () => {
  try {
    await generate();
  } catch (err) {
    setStatus(`Error: ${err.message}`);
  }
});

document.getElementById('copyBtn').addEventListener('click', async () => {
  const text = resultEl.textContent || '';
  await navigator.clipboard.writeText(text);
  setStatus('Copied to clipboard.');
});

checkBackend();
