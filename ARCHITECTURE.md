# Twiggy Genie — Architecture

## System Flow
User (Browser / MCP Client)
  │
  ├── Frontend Chat UI (HTML/JS on Vercel / localhost:5500)
  │     └── POST /chat  (Authorization: Bearer <token>)
  ▼
FastAPI Backend (Render: https://twiggy-genie-api-gbql.onrender.com)
  ├── Auth & Profile API (/api/eval/token, /auth/signup, /auth/login, /me)
  ├── Commerce API (search, menu, cart, orders + lifecycle simulator)
  ├── MCP Server (/mcp via Streamable HTTP, per-user bearer auth)
  └── Genie Agent (Gemini tool calling + 429 retry)
         │
         ▼
MCP Tools & Code-Level Guardrails
- search_restaurants, get_menu, add_to_cart, view_cart
- preview_order, place_order, track_order, cancel_order
         │
         ▼
Database (PostgreSQL on Render / SQLite locally)

## Components
- Frontend (`frontend/`): Static chat UI with Bearer token input and tool-call display.
- Backend (`backend/main.py`, `backend/agent.py`, `backend/mcp_server.py`, `backend/guardrails.py`): API routes, auth, MCP mount, code guardrails, and Gemini orchestration.
- Data layer (`backend/models.py`, `backend/database.py`, `backend/seed.py`): `users`, `restaurants`, `dishes`, `carts`, `cart_items`, `orders`.
- Evals (`backend/eval_25.py`): 25-intent evaluation runner.

## Data Model & Confirmation Gate
- Every cart and order belongs to a single user.
- `preview_order` creates a confirmation ID checked in code before `place_order` can succeed.
- Closed restaurants (`is_open = false`) cannot accept orders.

## Trade-offs
- Static HTML/JS frontend keeps deployment fast, at the cost of no live cart drawer or token streaming yet.
- MCP DNS rebinding protection is disabled for Render host routing, relying on bearer auth and code-level guardrails.
- Two `frontend` folders exist in the repo; keep them in sync or delete the unused copy before final handoff.