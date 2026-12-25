# Twiggy Genie — Architecture

## System Flow

User (Browser)
  │
  ▼
Frontend Chat UI (HTML/JS on Vercel / localhost:5500)
  │  POST /chat  (Authorization: Bearer <token>)
  ▼
FastAPI Backend (Render)
  ├── Auth & Profile API (/api/eval/token, signup/login)
  ├── Commerce API (search, menu, cart, orders)
  ├── MCP Server (/mcp via Streamable HTTP)
  └── Genie Agent (Gemini with tool calling + 429 retry)
         │
         ▼
MCP Tools & Code-Level Guardrails
  - search_restaurants, get_menu, add_to_cart, view_cart
  - preview_order, place_order, track_order, cancel_order
         │
         ▼
PostgreSQL Database