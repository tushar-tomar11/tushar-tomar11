# LinkedIn Style Post Generator

This repository contains a production-oriented starter for a **Chrome Extension + LLM backend** that helps users draft LinkedIn posts in a chosen creator's style.

## What this solves

Users struggle to write consistently in a style they admire. This app:
1. Collects visible post text from a LinkedIn profile page (client-side extension).
2. Sends posts to a backend for style analysis.
3. Lets the user choose output constraints (tone/length/topic).
4. Generates a draft post matching the extracted style profile.

---

## Architecture (Chrome Extension path)

### Extension (Manifest V3)
- `content.js`: Extracts post text from the currently open LinkedIn page.
- `popup.js`: UI flow (Analyze -> Show style profile -> Generate post).
- `background.js`: Broker for API communication with backend.

### Backend (FastAPI)
- `POST /analyze-style`: Accepts list of posts and returns normalized style profile JSON.
- `POST /generate-post`: Accepts style profile + topic + length/tone and returns a generated draft.
- `GET /health`: Returns backend status and whether the backend is running in `mock` or `openai` mode.

---

## Initial working check (before next step)

Use this flow first to validate everything end-to-end.

### 1) Start backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

> If `OPENAI_API_KEY` is not set, backend still works in **mock mode** for local testing.

### 2) Verify health
```bash
curl http://localhost:8000/health
```
Expected response shape:
```json
{"ok":true,"mode":"mock|openai","model":"..."}
```

### 3) Verify style analysis API
```bash
curl -X POST http://localhost:8000/analyze-style \
  -H 'Content-Type: application/json' \
  -d '{"posts":["Post A with enough length to be parsed and analyzed correctly.","Post B with formatting, spacing, and CTA style.","Post C demonstrating tone and sentence rhythm."]}'
```

### 4) Verify generation API
```bash
curl -X POST http://localhost:8000/generate-post \
  -H 'Content-Type: application/json' \
  -d '{"topic":"How consistency beats intensity","tone":"original","length":"medium","style_profile":{"tone":"professional","sentence_pattern":"short","structure":["hook","body","cta"],"vocabulary_traits":["clarity","execution"],"cta_pattern":"ask a question"}}'
```

### 5) Load extension
1. Open Chrome -> `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked**
4. Select the `extension/` folder
5. Open a LinkedIn profile posts/feed page and run the popup.

Popup status should show backend connectivity first.

---

## Safety and compliance notes
- Respect LinkedIn terms, privacy rights, and local laws.
- Prefer analyzing only content the user is authorized to view.
- Never store scraped text long-term without explicit user consent.
- Include a clear disclosure in UI that generated text must be reviewed before posting.

---

## Next milestones
- Improve resilient selectors in `content.js` (LinkedIn DOM changes often).
- Add streaming generation and retry logic in backend.
- Add persistence for user presets (style cards, favorite creators).
- Add quality score/rubric before final copy.
