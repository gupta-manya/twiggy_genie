
import json
import secrets
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, Field
from fastapi import Header
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# -----------------------------
# 1. APP INITIALIZATION
# -----------------------------

app = FastAPI(
    title="Twiggy Genie API",
    description="Food ordering backend powered by MCP and Gemini",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# 2. LOAD DATASET
# -----------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

def load_json(filename):
    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")
print("Total restaurants:", len(restaurants))
print("Total dishes:", len(dishes))

print("Restaurant cities:", set(r["city"] for r in restaurants))

print("Sample dish:", dishes[0])
print("Sample restaurant:", restaurants[0])
restaurant_map = {
    restaurant["id"]: restaurant
    for restaurant in restaurants
}

# -----------------------------
# 3. HELPER FUNCTIONS
# -----------------------------

def matches_diet(dish, diet):
    diet = diet.lower()

    if diet == "veg":
        return dish["veg_type"] == "veg"

    if diet == "egg":
        return dish["veg_type"] in ["veg", "egg"]

    if diet == "nonveg":
        return True

    if diet == "jain":
        return (
            dish["veg_type"] == "veg"
            and dish["jain_friendly"] is True
        )

    return False


def has_no_allergens(dish, allergens):
    dish_allergens = {
        a.lower() for a in dish["allergens"]
    }

    restricted = {
        a.strip().lower() for a in allergens
        if a.strip()
    }

    return dish_allergens.isdisjoint(restricted)


# -----------------------------
# 4. HEALTH CHECK
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API!",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "restaurants_loaded": len(restaurants),
        "dishes_loaded": len(dishes)
    }


# -----------------------------
# 5. RESTAURANT SEARCH
# -----------------------------

@app.get("/api/restaurants")
def get_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    open_only: bool = False
):
    results = restaurants

    if city:
        results = [
            r for r in results
            if r["city"].lower() == city.lower()
        ]

    if cuisine:
        results = [
            r for r in results
            if cuisine.lower() in r["cuisine"].lower()
        ]

    if open_only:
        results = [
            r for r in results
            if r["is_open"] is True
        ]

    return {
        "count": len(results),
        "restaurants": results
    }


# -----------------------------
# 6. RESTAURANT MENU
# -----------------------------

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    diet: Optional[str] = None,
    max_price: Optional[float] = None,
    allergens: Optional[str] = None
):
    restaurant = restaurant_map.get(restaurant_id)

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = [
        dish for dish in dishes
        if dish["restaurant_id"] == restaurant_id
    ]

    if diet:
        menu = [
            d for d in menu
            if matches_diet(d, diet)
        ]

    if max_price is not None:
        menu = [
            d for d in menu
            if d["price"] <= max_price
        ]

    if allergens:
        restricted = allergens.split(",")

        menu = [
            d for d in menu
            if has_no_allergens(d, restricted)
        ]

    return {
        "restaurant": restaurant,
        "count": len(menu),
        "menu": menu
    }


# -----------------------------
# 7. DISH SEARCH
# -----------------------------

@app.get("/api/dishes/search")
def search_dishes(
    city: Optional[str] = None,
    diet: Optional[str] = None,
    max_price: Optional[float] = None,
    allergens: Optional[str] = None,
    jain_only: bool = False,
    spice_level: Optional[int] = Query(None, ge=1, le=5)
):
    results = []

    restricted = allergens.split(",") if allergens else []

    for dish in dishes:
        restaurant = restaurant_map.get(
            dish["restaurant_id"]
        )
        
        

        if not restaurant:
            continue

        # Exclude closed restaurants
        if not restaurant["is_open"]:
            continue

        if city and restaurant["city"].lower() != city.lower():
            continue

        if diet and not matches_diet(dish, diet):
            continue

        if max_price is not None and dish["price"] > max_price:
            continue

        if not has_no_allergens(dish, restricted):
            continue

        if jain_only and not (
            dish["veg_type"] == "veg"
            and dish["jain_friendly"]
        ):
            continue

        if spice_level is not None:
            if dish["spice_level"] != spice_level:
                continue

        results.append({
            **dish,
            "restaurant_name": restaurant["name"],
            "city": restaurant["city"],
            "cuisine": restaurant["cuisine"],
            "restaurant_rating": restaurant["rating"]
        })

    return {
        "count": len(results),
        "results": results
    }

# ==========================================
# 8. USER PROFILES AND AUTHENTICATION
# ==========================================

# Temporary storage for development
users = {}
carts = defaultdict(dict)

confirmations = {}
orders = {}


class UserProfile(BaseModel):
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(gt=0)


class CartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)



def get_user(authorization: str | None):
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication token required"
        )

    # Handle Bearer prefix safely
    parts = authorization.strip().split()

    if len(parts) == 2 and parts[0].lower() == "bearer":
        token = parts[1]
    elif len(parts) == 1:
        token = parts[0]
    else:
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header format"
        )

    # Debug information (never print the actual token)
    print("Authorization header received:", True)
    print("Token found in users:", token in users)
    print("Number of active users:", len(users))

    user = users.get(token)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

    return token, user



# Evaluator-compatible user token endpoint
@app.post("/api/eval/token")
def create_eval_token(profile: UserProfile):
    allowed_diets = {"veg", "nonveg", "egg", "jain"}

    if profile.diet.lower() not in allowed_diets:
        raise HTTPException(400, "Invalid diet preference")

    if not any(
        r["city"].lower() == profile.city.lower()
        for r in restaurants
    ):
        raise HTTPException(400, "Unsupported city")

    token = secrets.token_urlsafe(32)

    users[token] = {
        "diet": profile.diet.lower(),
        "allergens": [a.lower() for a in profile.allergens],
        "city": profile.city,
        "budget": profile.budget
    }

    return {
        "access_token": token,
        "token_type": "bearer",
        "profile": users[token]
    }


# ==========================================
# 9. DIETARY VALIDATION
# ==========================================

def validate_dish_for_user(dish, restaurant, user):

    if not restaurant["is_open"]:
        raise HTTPException(
            400,
            "This restaurant is currently closed"
        )

    if restaurant["city"].lower() != user["city"].lower():
        raise HTTPException(
            400,
            "Restaurant is outside your selected city"
        )

    if not matches_diet(dish, user["diet"]):
        raise HTTPException(
            400,
            "This dish does not match your dietary preference"
        )

    if not has_no_allergens(dish, user["allergens"]):
        raise HTTPException(
            400,
            "This dish contains a restricted allergen"
        )


# ==========================================
# 10. ADD ITEM TO CART
# ==========================================

@app.post("/api/cart/items")
def add_to_cart(
    request: CartItemRequest,
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    dish = next(
        (d for d in dishes if d["id"] == request.dish_id),
        None
    )

    if not dish:
        raise HTTPException(404, "Dish not found")

    restaurant = restaurant_map.get(dish["restaurant_id"])

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    validate_dish_for_user(dish, restaurant, user)

    current_quantity = carts[token].get(
        dish["id"], {}
    ).get("quantity", 0)

    new_quantity = current_quantity + request.quantity
    new_subtotal = sum(
        item["price"] * item["quantity"]
        for item in carts[token].values()
    )

    new_subtotal += dish["price"] * request.quantity

    if new_subtotal > user["budget"]:
        raise HTTPException(
            400,
            f"Adding this item exceeds your budget of Rs. {user['budget']}"
        )

    carts[token][dish["id"]] = {
        "dish_id": dish["id"],
        "name": dish["name"],
        "restaurant_id": restaurant["id"],
        "restaurant_name": restaurant["name"],
        "price": dish["price"],
        "quantity": new_quantity
    }

    return {
        "message": "Item added to cart",
        "item": carts[token][dish["id"]],
        "cart_total": round(new_subtotal, 2)
    }


# ==========================================
# 11. VIEW CART
# ==========================================

@app.get("/api/cart")
def view_cart(
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    items = list(carts[token].values())

    subtotal = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    return {
        "items": items,
        "item_count": sum(i["quantity"] for i in items),
        "subtotal": round(subtotal, 2),
        "budget": user["budget"],
        "remaining_budget": round(user["budget"] - subtotal, 2)
    }


# ==========================================
# 12. REMOVE ITEM FROM CART
# ==========================================

@app.delete("/api/cart/items/{dish_id}")
def remove_from_cart(
    dish_id: str,
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    if dish_id not in carts[token]:
        raise HTTPException(
            404,
            "Dish not found in your cart"
        )

    del carts[token][dish_id]

    return {
        "message": "Item removed from cart",
        "remaining_items": list(carts[token].values())
    }


# ==========================================
# 13. CLEAR CART
# ==========================================

@app.delete("/api/cart")
def clear_cart(
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    carts[token].clear()

    return {
        "message": "Cart cleared successfully"
    }


# ==========================================
# 14. PREVIEW CART
# ==========================================

@app.post("/api/cart/preview")
def preview_cart(
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    items = list(carts[token].values())

    if not items:
        raise HTTPException(
            400,
            "Your cart is empty"
        )

    subtotal = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    return {
        "items": items,
        "subtotal": round(subtotal, 2),
        "budget": user["budget"],
        "within_budget": subtotal <= user["budget"],
        "requires_confirmation": True,
        "message": "Please review your cart before placing the order."
    }

# ==========================================
# 15. SECURE ORDER CONFIRMATION
# ==========================================

def get_validated_cart(token, user):
    """Revalidate cart items and calculate the current total."""

    items = []

    for dish_id, cart_item in carts[token].items():

        dish = next(
            (d for d in dishes if d["id"] == dish_id),
            None
        )

        if not dish:
            raise HTTPException(400, f"Dish {dish_id} no longer exists")

        restaurant = restaurant_map.get(dish["restaurant_id"])

        if not restaurant:
            raise HTTPException(400, "Restaurant no longer exists")

        validate_dish_for_user(dish, restaurant, user)

        # Reject stale prices instead of charging an outdated amount.
        if dish["price"] != cart_item["price"]:
            raise HTTPException(
                400,
                f"Price changed for {dish['name']}. Remove and add it again."
            )

        items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "price": dish["price"],
            "quantity": cart_item["quantity"]
        })

    if not items:
        raise HTTPException(400, "Your cart is empty")

    total = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    if total > user["budget"]:
        raise HTTPException(400, "Order exceeds your budget")

    return items, round(total, 2)


# ==========================================
# 16. GENERATE CONFIRMATION ID
# ==========================================

@app.post("/api/cart/confirm")
def generate_confirmation(
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    items, total = get_validated_cart(token, user)

    confirmation_id = secrets.token_urlsafe(32)

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    confirmations[confirmation_id] = {
        "user_token": token,
        "items": items,
        "total": total,
        "expires_at": expires_at,
        "used": False
    }

    return {
        "message": "Confirmation generated. Review your order before placing it.",
        "confirmation_id": confirmation_id,
        "items": items,
        "total": total,
        "expires_at": expires_at.isoformat()
    }


# ==========================================
# 17. PLACE ORDER
# ==========================================

class OrderConfirmationRequest(BaseModel):
    confirmation_id: str


@app.post("/api/orders")
def place_order(
    request: OrderConfirmationRequest,
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    confirmation = confirmations.get(request.confirmation_id)

    if not confirmation:
        raise HTTPException(400, "Invalid confirmation ID")

    if confirmation["user_token"] != token:
        raise HTTPException(403, "This confirmation belongs to another user")

    if confirmation["used"]:
        raise HTTPException(400, "Confirmation ID has already been used")

    if datetime.now(timezone.utc) > confirmation["expires_at"]:
        raise HTTPException(400, "Confirmation ID has expired")

    # Revalidate cart and compare it with the confirmed snapshot.
    current_items, current_total = get_validated_cart(token, user)

    if (
        current_items != confirmation["items"]
        or current_total != confirmation["total"]
    ):
        raise HTTPException(
            400,
            "Your cart has changed. Please preview and confirm again."
        )

    # Mark confirmation as used before creating the order.
    confirmation["used"] = True

    order_id = "ORD-" + secrets.token_hex(6).upper()

    order = {
        "order_id": order_id,
        "items": current_items,
        "total": current_total,
        "status": "placed",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    orders[order_id] = {
        **order,
        "user_token": token
    }

    # Empty the cart after successful order placement.
    carts[token].clear()

    return {
        "message": "Order placed successfully!",
        **order
    }


# ==========================================
# 18. VIEW ORDER HISTORY
# ==========================================

@app.get("/api/orders")
def get_order_history(
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    user_orders = [
        {
            key: value
            for key, value in order.items()
            if key != "user_token"
        }
        for order in orders.values()
        if order["user_token"] == token
    ]

    return {
        "count": len(user_orders),
        "orders": user_orders
    }


# ==========================================
# 19. TRACK SINGLE ORDER
# ==========================================

@app.get("/api/orders/{order_id}")
def track_order(
    order_id: str,
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    order = orders.get(order_id)

    if not order or order["user_token"] != token:
        raise HTTPException(404, "Order not found")

    return {
        key: value
        for key, value in order.items()
        if key != "user_token"
    }


# ==========================================
# 20. CANCEL ORDER
# ==========================================

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    authorization: str | None = Header(default=None)
):
    token, user = get_user(authorization)

    order = orders.get(order_id)

    if not order or order["user_token"] != token:
        raise HTTPException(404, "Order not found")

    if order["status"] != "placed":
        raise HTTPException(
            400,
            "Only placed orders can be cancelled"
        )

    order["status"] = "cancelled"
    order["cancelled_at"] = datetime.now(timezone.utc).isoformat()

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": order["status"]
    }
