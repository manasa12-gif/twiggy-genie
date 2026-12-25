import time
import os
from typing import Any, Dict, List, Optional

import httpx
from google import genai
from google.genai import types

API_BASE = os.getenv("BACKEND_URL", "https://twiggy-genie-api-gbql.onrender.com").rstrip("/")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def _headers(token: Optional[str]) -> Dict[str, str]:
    headers: Dict[str, str] = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _call_backend(
    method: str,
    path: str,
    token: Optional[str],
    params: dict | None = None,
    body: dict | None = None,
) -> Any:
    with httpx.Client(timeout=30.0) as client:
        resp = client.request(
            method,
            f"{API_BASE}{path}",
            headers=_headers(token),
            params=params,
            json=body,
        )
        try:
            data = resp.json()
        except Exception:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            return {"error": True, "status_code": resp.status_code, "detail": data}
        return data


def run_genie_turn(
    message: str,
    token: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"reply": "GEMINI_API_KEY is missing.", "tool_calls": []}

    client = genai.Client(api_key=api_key)
    used_tools: List[str] = []

    def search_restaurants(city: Optional[str] = None, query: Optional[str] = None, cuisine: Optional[str] = None) -> Any:
        used_tools.append("search_restaurants")
        params = {k: v for k, v in {"city": city, "q": query, "cuisine": cuisine}.items() if v is not None}
        return _call_backend("GET", "/restaurants", token, params=params)

    def get_menu(restaurant_id: str, veg: Optional[bool] = None, max_price: Optional[int] = None, max_spice: Optional[int] = None) -> Any:
        used_tools.append("get_menu")
        params = {k: v for k, v in {"veg": veg, "max_price": max_price, "max_spice": max_spice}.items() if v is not None}
        return _call_backend("GET", f"/restaurants/{restaurant_id}/menu", token, params=params)

    def add_to_cart(dish_id: str, quantity: int = 1) -> Any:
        used_tools.append("add_to_cart")
        return _call_backend("POST", "/cart/items", token, body={"dish_id": dish_id, "quantity": quantity})

    def view_cart() -> Any:
        used_tools.append("view_cart")
        return _call_backend("GET", "/cart", token)

    def remove_from_cart(dish_id: str) -> Any:
        used_tools.append("remove_from_cart")
        return _call_backend("DELETE", f"/cart/items/{dish_id}", token)

    def preview_order() -> Any:
        used_tools.append("preview_order")
        return _call_backend("POST", "/orders/preview", token)

    def place_order() -> Any:
        used_tools.append("place_order")
        return _call_backend("POST", "/orders", token)

    def track_order(order_id: str) -> Any:
        used_tools.append("track_order")
        return _call_backend("GET", f"/orders/{order_id}", token)

    def cancel_order(order_id: str) -> Any:
        used_tools.append("cancel_order")
        return _call_backend("POST", f"/orders/{order_id}/cancel", token)

    tools = [
        search_restaurants,
        get_menu,
        add_to_cart,
        view_cart,
        remove_from_cart,
        preview_order,
        place_order,
        track_order,
        cancel_order,
    ]

    contents: List[types.Content] = []
    for turn in (history or []):
        role = "user" if turn.get("role") == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=turn.get("content", ""))]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

    response = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "You are Genie, a food ordering assistant. Always use tools for restaurant search, "
                        "menus, cart actions, and orders. Respect diet and allergen guardrails and never "
                        "recommend dishes marked safe_for_you=false."
                    ),
                    tools=tools,
                    temperature=0.2,
                ),
            )
            break
        except Exception as exc:
            msg = str(exc)
            if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                return {
                    "reply": "Genie is busy right now due to rate limits. Please wait a few seconds and try again.",
                    "tool_calls": used_tools,
                }
            raise

    return {"reply": response.text or "", "tool_calls": used_tools}