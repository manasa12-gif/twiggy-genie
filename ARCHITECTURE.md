# Twiggy Genie Architecture

## Overview
Client (Vercel static UI) -> FastAPI backend (Render) -> Gemini tool-calling agent + PostgreSQL/SQLite data layer.

## Components
- `frontend/` (deployed from `frontend` root on Vercel): Static chat UI with Bearer token input and tool-call display.
- `backend/main.py` & `backend/agent.py`: API routes, auth, guardrails, and Gemini tool orchestration (`search_restaurants`, `get_menu`, cart, orders).
- `backend/models.py`, `backend/database.py`, `backend/seed.py`: Data models and seed data (`restaurants`, `dishes`, carts, orders).
- `backend/eval_25.py`: 25-case evaluation harness.

## Trade-offs
- Static HTML/JS frontend keeps deployment simple and fast, at the cost of no live cart drawer or token streaming yet.
- Two `frontend` folders exist (`root/frontend` and `backend/frontend`); keep them in sync or consolidate to avoid drift.