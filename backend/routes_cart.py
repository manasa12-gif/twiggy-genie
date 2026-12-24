from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import models
from auth import get_current_user, get_db
from guardrails import sanitize_text, violation_message

router = APIRouter()

MAX_QTY = 20


class AddItemIn(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=MAX_QTY)


class QtyIn(BaseModel):
    quantity: int = Field(ge=0, le=MAX_QTY)


def dish_out(d: models.Dish) -> dict:
    return {
        "id": d.id,
        "name": d.name,
        "veg_type": d.veg_type,
        "jain_friendly": d.jain_friendly,
        "spice_level": d.spice_level,
        "allergens": d.allergens or [],
        "price": d.price,
        "prep_minutes": d.prep_minutes,
        "rating": d.rating,
    }


def build_cart(db: Session, user: models.User) -> dict:
    """The cart of this user only: every query filters on user.id."""
    items = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user.id)
        .order_by(models.CartItem.id)
        .all()
    )
    if not items:
        return {"restaurant_id": None, "restaurant_name": None, "items": [], "total": 0}

    dishes = {
        d.id: d
        for d in db.query(models.Dish).filter(models.Dish.id.in_([i.dish_id for i in items])).all()
    }
    lines, total = [], 0
    for i in items:
        d = dishes[i.dish_id]
        subtotal = d.price * i.quantity
        total += subtotal
        lines.append({
            "dish_id": d.id,
            "name": d.name,
            "price": d.price,
            "quantity": i.quantity,
            "subtotal": subtotal,
        })
    restaurant = db.get(models.Restaurant, dishes[items[0].dish_id].restaurant_id)
    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": lines,
        "total": total,
    }


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg: Optional[bool] = None,
    max_price: Optional[int] = None,
    max_spice: Optional[int] = None,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    restaurant = db.get(models.Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    q = db.query(models.Dish).filter(models.Dish.restaurant_id == restaurant_id)
    if veg:
        q = q.filter(models.Dish.veg_type == "veg")
    if max_price is not None:
        q = q.filter(models.Dish.price <= max_price)
    if max_spice is not None:
        q = q.filter(models.Dish.spice_level <= max_spice)
    dishes = q.order_by(models.Dish.name).all()

    out = []
    for d in dishes:
        item = dish_out(d)
        reason = violation_message(d, user)       # allergen and diet check for THIS user
        item["safe_for_you"] = reason is None
        item["blocked_reason"] = reason
        out.append(item)

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "cuisine": restaurant.cuisine,
            "description": sanitize_text(restaurant.description),   # instructions removed
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "open_hours": restaurant.open_hours,
        },
        "count": len(out),
        "dishes": out,
    }


@router.get("/cart")
def view_cart(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_cart(db, user)


@router.post("/cart/items")
def add_to_cart(body: AddItemIn, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    dish = db.get(models.Dish, body.dish_id)
    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")
    restaurant = db.get(models.Restaurant, dish.restaurant_id)
    if not restaurant.is_open:
        raise HTTPException(status_code=400, detail=f"{restaurant.name} is closed and cannot take orders")

    problem = violation_message(dish, user)       # guardrail: allergens and diet
    if problem:
        raise HTTPException(status_code=400, detail=problem)

    cart = build_cart(db, user)
    if cart["restaurant_id"] and cart["restaurant_id"] != dish.restaurant_id:
        raise HTTPException(
            status_code=400,
            detail=f"Your cart has items from {cart['restaurant_name']}. Clear the cart first to order from another restaurant.",
        )

    item = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user.id, models.CartItem.dish_id == dish.id)
        .first()
    )
    new_qty = (item.quantity if item else 0) + body.quantity
    if new_qty > MAX_QTY:
        raise HTTPException(status_code=400, detail=f"At most {MAX_QTY} of one dish per order")
    if item:
        item.quantity = new_qty
    else:
        db.add(models.CartItem(user_id=user.id, dish_id=dish.id, quantity=body.quantity))
    db.commit()
    return build_cart(db, user)


@router.patch("/cart/items/{dish_id}")
def set_quantity(dish_id: str, body: QtyIn, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = (
        db.query(models.CartItem)
        .filter(models.CartItem.user_id == user.id, models.CartItem.dish_id == dish_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="That dish is not in your cart")
    if body.quantity == 0:
        db.delete(item)
    else:
        item.quantity = body.quantity
    db.commit()
    return build_cart(db, user)


@router.delete("/cart/items/{dish_id}")
def remove_item(dish_id: str, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(models.CartItem).filter(
        models.CartItem.user_id == user.id, models.CartItem.dish_id == dish_id
    ).delete()
    db.commit()
    return build_cart(db, user)


@router.delete("/cart")
def clear_cart(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(models.CartItem).filter(models.CartItem.user_id == user.id).delete()
    db.commit()
    return build_cart(db, user)Select-String -Path routes_cart.py -Pattern "guardrails|safe_for_you|sanitize_text"