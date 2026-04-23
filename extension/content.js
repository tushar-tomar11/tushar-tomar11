const POST_SELECTORS = [
  '[data-urn*="activity"] .update-components-text',
  '.feed-shared-update-v2__description-wrapper',
  '.update-components-text'
];

function pickPostNodes() {
  for (const selector of POST_SELECTORS) {
    const nodes = document.querySelectorAll(selector);
    if (nodes.length > 0) {
      return Array.from(nodes);
    }
  }
  return [];
}

function normalizeText(text) {
  return text.replace(/\s+/g, ' ').trim();
}

function extractPostTexts(limit = 15) {
  const nodes = pickPostNodes();
  const unique = new Set();

  for (const node of nodes) {
    const text = normalizeText(node.textContent || '');
    if (text.length > 80) unique.add(text);
    if (unique.size >= limit) break;
  }

  return Array.from(unique);
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === 'EXTRACT_POSTS') {
    const posts = extractPostTexts(message.limit || 15);
    sendResponse({ posts, count: posts.length });
  }

  return true;
});
