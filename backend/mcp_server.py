import os
from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP

API_BASE_URL = os.getenv(
    "TWIGGY_API_BASE_URL",
    "https://twiggy-genie-api-gbql.onrender.com",
).rstrip("/")

mcp = FastMCP("twiggy-genie")


def _headers(token: str | None) -> dict[str, str]:
    headers = {"accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token.removeprefix('Bearer ').strip()}"
    return headers


async def _request(
    method: str,
    path: str,
    token: str | None = None,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = f"{API_BASE_URL}{path}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.request(
            method=method,
            url=url,
            headers=_headers(token),
            params=params,
            json=json_body,
        )
        try:
            data = resp.json()
        except Exception:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            return {"error": True, "status_code": resp.status_code, "detail": data}
        return data


# 1. Search restaurants
@mcp.tool()
async def search_restaurants(
    city: str | None = None,
    query: str | None = None,
    cuisine: str | None = None,
    token: str | None = None,
) -> dict[str, Any]:
    """Search restaurants by city, query, or cuisine."""
    params = {
        k: v
        for k, v in {"city": city, "q": query, "cuisine": cuisine}.items()
        if v is not None
    }
    data = await _request("GET", "/restaurants", token=token, params=params)
    if isinstance(data, list):
        return {"restaurants": data, "count": len(data)}
    return data


# 2. Get menu (with diet/allergen safety flags)
@mcp.tool()
async def get_menu(
    restaurant_id: str,
    token: str | None = None,
) -> dict[str, Any]:
    """Get a restaurant menu including safe_for_you and blocked_reason per dish."""
    return await _request("GET", f"/restaurants/{restaurant_id}/menu", token=token)


# 3. Add item to cart
@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    notes: str | None = None,
    token: str = "",
) -> dict[str, Any]:
    """Add a safe dish to the cart (guardrails enforce diet, allergens, and notes)."""
    payload = {"dish_id": dish_id, "quantity": quantity, "notes": notes}
    return await _request("POST", "/cart/items", token=token, json_body=payload)


# 4. View cart
@mcp.tool()
async def view_cart(token: str) -> dict[str, Any]:
    """View the current user's cart."""
    return await _request("GET", "/cart", token=token)


# 5. Remove item from cart
@mcp.tool()
async def remove_from_cart(item_id: str, token: str) -> dict[str, Any]:
    """Remove an item from the current user's cart."""
    return await _request("DELETE", f"/cart/items/{item_id}", token=token)


# 6. Preview order
@mcp.tool()
async def preview_order(token: str) -> dict[str, Any]:
    """Preview order totals and items before placing."""
    return await _request("POST", "/orders/preview", token=token)


# 7. Place order
@mcp.tool()
async def place_order(token: str, notes: str | None = None) -> dict[str, Any]:
    """Place an order from the current cart and get a confirmation ID."""
    body = {"notes": notes} if notes is not None else {}
    return await _request("POST", "/orders", token=token, json_body=body)


# 8. Track order
@mcp.tool()
async def track_order(order_id: str, token: str = "") -> dict[str, Any]:
    """Track an order's live simulated status."""
    return await _request("GET", f"/orders/{order_id}", token=token)


# 9. Cancel order
@mcp.tool()
async def cancel_order(order_id: str, token: str = "") -> dict[str, Any]:
    """Cancel an existing order."""
    return await _request("POST", f"/orders/{order_id}/cancel", token=token)


if __name__ == "__main__":
    mcp.run()