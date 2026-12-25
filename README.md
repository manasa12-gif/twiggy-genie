# Twiggy Genie

Food-ordering assistant for **Twiggy Genie**, backed by a FastAPI service on Render, PostgreSQL (Neon), and a static chat UI hosted on Vercel.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system overview and request flow.

- `backend/` — FastAPI app, tool-calling agent (Gemini), auth, and `eval_25.py` test suite.
- `backend/frontend/` — Static chat UI (`index.html`) deployed to Vercel with Root Directory set to `frontend`.

## Setup

1. Copy `backend/.env.example` to `backend/.env` and fill in `DATABASE_URL`, `GEMINI_API_KEY`, and `JWT_SECRET` (never commit `.env`).
2. Install backend dependencies and run the API locally.
3. Serve `backend/frontend/index.html` on `http://localhost:5500` (or open the live Vercel URL) and paste a Bearer token (without `Bearer `).

## Feature Status

- **Backend API & Agent:** Live on Render (tool calling with `search_restaurants`, `get_menu`, cart/order flows).
- **Frontend Chat UI:** Live on Vercel — `<https://twiggy-genie-frontend-chi.vercel.app/>` (verified end-to-end with Bearer token auth).
- **Documentation:** `ARCHITECTURE.md` and `README.md` updated and pushed to `origin/main`.

## Evaluation Results

- `eval_25.py`: **25/25** passing.
## Eval Details
- Score: 25/25 (`eval_25.py`)
- Task success: Not recorded
- Constraint violations: Not recorded
- Avg tool calls: Not recorded
- Latency / Cost: Not recorded
- One bug/failure we fixed: Root directory & deployment config on Vercel/Render

## Test Login
- Demo/test account: Check `backend/` auth/seed notes (do not paste real passwords or secrets)

## AI Usage Log

- Used AI assistance during development, debugging, deployment setup (Render/Vercel root directory and static preset), and documentation drafting.