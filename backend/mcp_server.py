
import json
import httpx
import os

from mcp.server import MCPServer

# ----------------------------------
# MCP SERVER INITIALIZATION
# ----------------------------------

API_BASE = "http://127.0.0.1:8000"

mcp = MCPServer(
    "Twiggy Genie",
    instructions=(
        "You are a food ordering assistant. "
        "Help users discover restaurants and dishes. "
        "Respect dietary preferences, allergens and budgets. "
        "Never claim an order was placed unless the backend confirms it."
    )
)


# ----------------------------------
# HELPER: CALL FASTAPI
# ----------------------------------

from typing import Optional, Any

def call_api(
    endpoint: str,
    params: Optional[dict[str, Any]] = None,
    method: str = "GET",
    data: Optional[dict[str, Any]] = None,
    authenticated: bool = False
):
    try:
        headers = {}

        if authenticated:
            token = os.getenv("TWIGGY_USER_TOKEN")

            if not token:
                return {"error": "User authentication token not configured"}

            headers["Authorization"] = f"Bearer {token}"

        response = httpx.request(
            method=method,
            url=f"{API_BASE}{endpoint}",
            params=params,
            json=data,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as e:
        return {
            "error": f"Backend returned HTTP {e.response.status_code}",
            "detail": e.response.text
        }

    except httpx.RequestError as e:
        return {
            "error": "Could not connect to Twiggy Genie backend",
            "detail": str(e)
        }

# ----------------------------------
# TOOL 1: SEARCH RESTAURANTS
# ----------------------------------

@mcp.tool()
def search_restaurants(
    city: str,
    cuisine: str = "",
    open_only: bool = True
) -> str:
    """Search restaurants by city and optional cuisine."""

    result = call_api(
        "/api/restaurants",
        {
            "city": city,
            "cuisine": cuisine or None,
            "open_only": open_only
        }
    )

    return json.dumps(result, ensure_ascii=False)


# ----------------------------------
# TOOL 2: SEARCH DISHES
# ----------------------------------

@mcp.tool()
def search_dishes(
    city: str,
    diet: str = "veg",
    max_price: float = 1000,
    allergens: str = ""
) -> str:
    """Search dishes using city, dietary preference, budget and allergens."""

    result = call_api(
        "/api/dishes/search",
        {
            "city": city,
            "diet": diet,
            "max_price": max_price,
            "allergens": allergens
        }
    )

    return json.dumps(result, ensure_ascii=False)


# ----------------------------------
# TOOL 3: GET RESTAURANT MENU
# ----------------------------------

@mcp.tool()
def get_menu(
    restaurant_id: str,
    diet: str = "",
    max_price: float = 0,
    allergens: str = ""
) -> str:
    """Get a restaurant menu with optional dietary and price filters."""

    params = {}

    if diet:
        params["diet"] = diet

    if max_price > 0:
        params["max_price"] = max_price

    if allergens:
        params["allergens"] = allergens

    result = call_api(
        f"/api/restaurants/{restaurant_id}/menu",
        params
    )

    return json.dumps(result, ensure_ascii=False)

# ----------------------------------
# TOOL 4: ADD TO CART
# ----------------------------------

@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1) -> str:
    """Add a dish to the authenticated user's cart."""

    result = call_api(
        "/api/cart/items",
        method="POST",
        data={
            "dish_id": dish_id,
            "quantity": quantity
        },
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 5: VIEW CART
# ----------------------------------

@mcp.tool()
def view_cart() -> str:
    """View the authenticated user's shopping cart."""

    result = call_api(
        "/api/cart",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 6: PREVIEW ORDER
# ----------------------------------

@mcp.tool()
def preview_order() -> str:
    """Validate the cart and preview the order total before confirmation."""

    result = call_api(
        "/api/cart/preview",
        method="POST",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 7: CONFIRM ORDER
# ----------------------------------

@mcp.tool()
def confirm_order() -> str:
    """Generate an order confirmation summary and confirmation ID."""

    result = call_api(
        "/api/cart/confirm",
        method="POST",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 8: PLACE ORDER
# ----------------------------------

@mcp.tool()
def place_order(confirmation_id: str) -> str:
    """Place an order using a valid confirmation ID after user approval."""

    result = call_api(
        "/api/orders",
        method="POST",
        data={
            "confirmation_id": confirmation_id
        },
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 9: REMOVE FROM CART
# ----------------------------------

@mcp.tool()
def remove_from_cart(dish_id: str) -> str:
    """Remove a dish from the authenticated user's cart."""

    result = call_api(
        f"/api/cart/items/{dish_id}",
        method="DELETE",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 10: TRACK ORDER
# ----------------------------------

@mcp.tool()
def track_order(order_id: str) -> str:
    """Track the status of an order belonging to the authenticated user."""

    result = call_api(
        f"/api/orders/{order_id}",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# TOOL 11: CANCEL ORDER
# ----------------------------------

@mcp.tool()
def cancel_order(order_id: str) -> str:
    """Cancel an eligible order belonging to the authenticated user."""

    result = call_api(
        f"/api/orders/{order_id}/cancel",
        method="POST",
        authenticated=True
    )

    return json.dumps(result, ensure_ascii=False)
# ----------------------------------
# START MCP SERVER
# ----------------------------------

if __name__ == "__main__":
    mcp.run()
