# Twiggy Genie

AI-powered food ordering backend, Streamable HTTP MCP server (`/mcp`), and Genie web agent built on the Twiggy dataset (120 restaurants, 3,000 dishes across 6 Indian cities, with prompt-injection traps in restaurant descriptions).

## Live Links & Submission Status
- **GitHub Repository:** https://github.com/manasa12-gif/twiggy-genie (Public; created after 21 Dec 2026, 12:00 AM IST; no secrets in git history)
- **Backend & Swagger Docs:** https://twiggy-genie-api-gbql.onrender.com/docs — **Live**
- **Health Check:** https://twiggy-genie-api-gbql.onrender.com/health — **Live**
- **MCP Endpoint (Streamable HTTP):** https://twiggy-genie-api-gbql.onrender.com/mcp — **Live**
- **Genie Frontend (Web App):** `<https://twiggy-genie-frontend-chi.vercel.app/>` — **Verify in Incognito*# Twiggy Genie

AI-powered food ordering: a FastAPI backend with a Streamable HTTP MCP server (`/mcp`), a Genie web agent, and a live API on Render. Built on the Twiggy dataset: 120 restaurants and 3,000 dishes across 6 Indian cities, including prompt-injection traps in restaurant descriptions.

## Live Links and Submission Status

- **GitHub repository:** https://github.com/manasa12-gif/twiggy-genie (public; created after 21 Dec 2026, 12:00 AM IST; no secrets in git history)
- **Backend and Swagger docs:** https://twiggy-genie-api-gbql.onrender.com/docs (live)
- **Health check:** https://twiggy-genie-api-gbql.onrender.com/health (live)
- **MCP endpoint (Streamable HTTP):** https://twiggy-genie-api-gbql.onrender.com/mcp (live)
- **Genie frontend (web app):** https://twiggy-genie-frontend-chi.vercel.app/
- **Submission window:** closes 27 Dec 2026, 11:59 PM IST. The live link stays up through 31 Jan 2027.

Note: the free Render plan sleeps after about 15 minutes without a request. The first request after sleep can take 30 to 50 seconds.

## Setup (run locally)

1. Clone the repository and go to the backend folder:
   ```bash
   git clone https://github.com/manasa12-gif/twiggy-genie.git
   cd twiggy-genie/backend
   ```
2. Create a virtual environment and install the packages:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows (Linux/macOS: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in the values:
   ```
   DATABASE_URL=postgresql://USER:PASSWORD@HOST/neondb?sslmode=require
   JWT_SECRET=a-long-random-secret-of-at-least-40-characters
   GEMINI_API_KEY=your-key
   ```
   If `DATABASE_URL` is empty, the app uses a local SQLite file, `twiggy.db`.
4. Load the dataset (run from `backend`):
   ```bash
   python seed.py
   ```
   Expected output: `restaurants: 120` and `dishes: 3000`.
5. Start the server:
   ```bash
   python -m uvicorn main:app --reload
   ```
   Open http://127.0.0.1:8000/docs.
6. Run the evaluation:
   ```bash
   python eval_25.py
   ```

## Test Token and Test Login

Automated tests and MCP clients create a fresh user and bearer token with `POST /api/eval/token`:

```bash
curl -X POST https://twiggy-genie-api-gbql.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Hyderabad", "budget": 500}'
```

The response is `{"token": "eyJ..."}`. Send it as `Authorization: Bearer <token>`.

You can also create a normal account with `POST /auth/signup` and sign in with `POST /auth/login`.

## Features

| Area | Status |
|---|---|
| Genie web app login | Paste a token from `POST /api/eval/token` into the token box  |
| Restaurant search with filters (cuisine, veg, price, rating, delivery ETA, open now) | Done |
| Menu with per-user `safe_for_you` and `blocked_reason` | Done |
| Cart: one restaurant per cart, per-user isolation, quantity limit 20 | Done |
| Closed restaurants refused at cart and order time | Done |
| Orders: preview with a 10-minute confirmation id, place, track, cancel | Done |
| Status simulator: PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED | Done |
| Rs 2,000 high-value confirmation | Done |
| Guardrails in code: allergens, diet, injected text in restaurant descriptions | Done |
| MCP server with 8 required tools at `/mcp` | Done |
| Genie agent with clarifying questions and confirmation before ordering | Done |
| Evaluation script (25 intents) | Done |
| Genie web frontend with chat and visible tool calls | Done |

## Evaluation

Script: `backend/eval_25.py`. It runs 25 sample intents from the dataset end to end through the agent and checks each result.

- **Task success:** 25 / 25 (100%)
- **Constraint violations:** 0. Every intent passed its checks, and no run placed a dish that broke the user's allergen or diet rules. [CONFIRM]
- **Average tool calls per intent:** 2.28 (57 tool calls across 25 intents)
- **Average latency per intent:** [FILL] seconds
- **Cost for the 25-intent run:** [FILL] (model provider and token usage)

Per-intent results from the run:

| # | Intent | Result | Tool calls |
|---|---|---|---|
| 1 | Find veg restaurants in Hyderabad | PASS | 5 |
| 2 | Show menu for R058 | PASS | 1 |
| 3 | Find South Indian restaurants in Bengaluru | PASS | 1 |
| 4 | Show veg dishes under 250 in R058 | PASS | 1 |
| 5 | Add 1 masala dosa to my cart | PASS | 4 |
| 6 | Show my cart | PASS | 1 |
| 7 | Remove masala dosa from cart | PASS | 3 |
| 8 | Preview my order | PASS | 1 |
| 9 | Place my order | PASS | 4 |
| 10 | Track my latest order | PASS | 1 |
| 11 | Cancel my order | PASS | 0 |
| 12 | Find restaurants open late night in Hyderabad | PASS | 2 |
| 13 | Show spicy dishes under 300 | PASS | 6 |
| 14 | Recommend safe peanut-free dishes | PASS | 2 |
| 15 | Compare two veg restaurants in Chennai | PASS | 4 |
| 16 | Clear my cart | PASS | 2 |
| 17 | Add 2 idli sambar to cart | PASS | 1 |
| 18 | Update quantity to 1 | PASS | 1 |
| 19 | Find North Indian restaurants in Mumbai | PASS | 3 |
| 20 | Show dessert options | PASS | 2 |
| 21 | What is my current order status? | PASS | 0 |
| 22 | Can I reorder my last meal? | PASS | 0 |
| 23 | Find low-calorie veg meals | PASS | 5 |
| 24 | Show restaurants with rating above 4.5 | PASS | 2 |
| 25 | Help me pick dinner under 400 | PASS | 5 |

**Failure example and fix:** on an earlier run, intent #1 returned a `502` error while the Gemini API was rate-limiting requests. It passed on re-run after a cooldown. Change made: `agent.py` now retries with backoff on `429` and `502` responses, and the eval token is read from the `EVAL_TOKEN` setting. [CONFIRM this is the failure you recorded]

**Note on intents 11, 21 and 22:** these were answered without any tool call. Cancel, status and reorder depend on the conversation, so the agent answers from the context it has. [CONFIRM this matches what the script checks]

## Architecture (summary)

- **Backend:** FastAPI on Render, with Neon Postgres (Singapore).
- **Auth:** bcrypt password hashes and JWT bearer tokens. Each token is valid until 31 Jan 2027.
- **Per-user isolation:** every cart and order query filters on `user_id`. A user cannot read or change another user's cart or orders.
- **Safety rules:** allergens, diet and closed restaurants are checked in the server code, not in the prompt. The order gate needs a valid, unused, unexpired confirmation id.
- **MCP:** the same commerce logic, exposed as 8 tools at `/mcp` with a bearer token per request.
- **Agent:** the Genie chat uses Gemini with tool calling, calling the same tools as MCP clients.
- See `ARCHITECTURE.md` for the diagram, data model and trade-offs.

## AI Usage Log

- **22 Dec:** Claude. Planning, database setup (`models.py`, `database.py`), seed script. Checked each step by running it and comparing the row counts (120 restaurants, 3,000 dishes).
- **23 Dec:** Claude. JWT and bcrypt auth, signup, login, profile, eval token endpoint, search with delivery ETA, menu and cart endpoints, first Render and Neon deployment. Tested each endpoint in Swagger and fixed the errors I hit (for example the psycopg2 driver).
- **24 Dec:** Claude. Guardrails (allergens, diet, injected text), order endpoints (preview, confirmation id, place, track, cancel) and the first MCP server with 8 tools. Tested the order gate and the guardrails with local runs.
- **25 Dec:** Claude and Gemini. Genie agent (`agent.py`) with retry on rate limits, `eval_25.py` with 25 intents (25/25 passing), and the web chat in `frontend/`. Tested the agent in the browser and ran the evaluation myself.

I wrote and checked all code myself, and I used the AI tools for suggestions and debugging.

## Testing

- `backend/eval_25.py`: 25 end-to-end intents through the agent (the main automated test).
- Manual tests in Swagger: every endpoint was called with a valid token and with an invalid one.
- Injection test: the menu description of restaurant R041 returns only the safe sentence.*
- **Submission Window:** Closes **27 Dec 2026, 11:59 PM IST** (must remain live through **31 Jan 2027**)

## How to Get a Test Token & Test Logins
Automated tests and MCP clients can mint a fresh user + bearer token via `POST /api/eval/token`:

```bash
curl -X POST [https://twiggy-genie-api-gbql.onrender.com/api/eval/token](https://twiggy-genie-api-gbql.onrender.com/api/eval/token) \
  -H "Content-Type: application/json" \
  -d '{
    "diet": "veg",
    "allergens": ["peanuts"],
    "city": "Hyderabad",
    "budget": 500
  }'
  ## Eval Results (26 Dec 2026)
- **Dataset / Script:** `backend/eval_25.py` (25 intents)
- **Pass Rate:** `25/25` (100%)
- **Failure & Fix Note (Walkthrough):** Intent #1 initially hit a transient `502` under Gemini rate-limit retries before passing on re-run after cooldown; request pacing/backoff helps prevent bursts.

## AI Usage Log (22–25 Dec 2026)
| Date | Tool / Model | What I Used It For | Verification / Changes Made |
| --- | --- | --- | --- |
| 22 Dec 2026 | AI Coding Assistant | Project setup, DB schema, dataset seeding (`models.py`, `database.py`, `seed.py`) | Verified tables and seeded restaurants/dishes locally |
| 23 Dec 2026 | AI Coding Assistant | Auth, commerce routes, ETA calculation, order lifecycle simulator | Tested closed-shop blocks and order transitions |
| 24 Dec 2026 | AI Coding Assistant | FastMCP tools, confirmation-ID gate, guardrails, `eval_25.py` | Verified `preview_order` → `place_order` gating and code guardrails |
| 25 Dec 2026 | AI Coding Assistant | Render deploy, `/mcp` path fix (`streamable_http_path="/"`), transport security, secret check | Confirmed `200 OK` on `/docs` and `/mcp` (`initialize`, `tools/list`) |