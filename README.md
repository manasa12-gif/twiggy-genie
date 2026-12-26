# Twiggy Genie

AI-powered food ordering backend, Streamable HTTP MCP server (`/mcp`), and Genie web agent built on the Twiggy dataset (120 restaurants, 3,000 dishes across 6 Indian cities, with prompt-injection traps in restaurant descriptions).

## Live Links & Submission Status
- **GitHub Repository:** https://github.com/manasa12-gif/twiggy-genie (Public; created after 21 Dec 2026, 12:00 AM IST; no secrets in git history)
- **Backend & Swagger Docs:** https://twiggy-genie-api-gbql.onrender.com/docs — **Live**
- **Health Check:** https://twiggy-genie-api-gbql.onrender.com/health — **Live**
- **MCP Endpoint (Streamable HTTP):** https://twiggy-genie-api-gbql.onrender.com/mcp — **Live**
- **Genie Frontend (Web App):** `<https://twiggy-genie-frontend-chi.vercel.app/>` — **Verify in Incognito**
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