# Twiggy Genie

Food ordering through any MCP-capable AI assistant, built for India AI Open Round 2.

Live API docs: https://twiggy-genie-api-gbql.onrender.com/docs
Status: work in progress.

## AI usage log
- 22 Dec: used Claude for planning and code guidance (database setup, models, seed script). I ran and checked each step myself.
- 23 Dec: used Claude for auth (JWT, bcrypt), signup/login/profile endpoints, the eval token endpoint, the first deployment (Neon + Render), restaurant search with delivery ETA, and menu/cart endpoints. I ran and tested each endpoint myself.
* 24 Dec: used AI for safety guardrails (allergens, diet, injected text), order endpoints (preview, place, track, cancel), deployment, and MCP server (`mcp_server.py`) setup with 8 tools. I ran and tested each endpoint and tool myself.
