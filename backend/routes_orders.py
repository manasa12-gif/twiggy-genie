import math
import os
import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

import models
from auth import get_current_user, get_db
from eta import delivery_eta, travel_minutes
from guardrails import HIGH_VALUE_LIMIT, violation_message
from routes_cart import build_cart

router = APIRouter()

CONFIRMATION_MINUTES = 10                                        # a preview is valid for 10 minutes
SIM_SECONDS_PER_MIN = float(os.getenv("SIM_SECONDS_PER_MIN", "2"))  # simulator: 1 delivery minute = 2 real seconds

# (share of the total time that must pass, status)
STAGES = [
    (0.00, "PLACED"),
    (0.10, "ACCEPTED"),
    (0.25, "PREPARING"),
    (0.65, "OUT_FOR_DELIVERY"),
    (1.00, "DELIVERED"),
]
FLOW = [name for _, name in STAGES]
CANCELLABLE = {"PLACED", "ACCEPTED", "PREPARING"}


class PlaceIn(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False


def checked_cart(db: Session, user: models.User):
    """The user's cart, after every safety rule has been applied in code."""
    cart = build_cart(db, user)
    if not cart["items"]:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    restaurant = db.get(models.Restaurant, cart["restaurant_id"])
    if not restaurant.is_open:
        raise HTTPException(status_code=400, detail=f"{restaurant.name} is closed and cannot take orders")

    dishes = {
        d.id: d
        for d in db.query(models.Dish).filter(models.Dish.id.in_([i["dish_id"] for i in cart["items"]])).all()
    }
    problems = [m for m in (violation_message(dishes[i["dish_id"]], user) for i in cart["items"]) if m]
    if problems:
        raise HTTPException(status_code=400, detail="Order blocked by safety rules: " + " | ".join(problems))
    return cart, restaurant, dishes


def cart_signature(cart: dict) -> list:
    return [[i["dish_id"], i["quantity"]] for i in sorted(cart["items"], key=lambda x: x["dish_id"])]


def order_eta(user: models.User, restaurant: models.Restaurant, dishes: dict) -> int:
    prep = max(d.prep_minutes for d in dishes.values())          # the slowest dish decides
    travel = travel_minutes(user.lat, user.lng, restaurant.lat, restaurant.lng)
    return delivery_eta(prep, travel)


def progress(order: models.Order) -> float:
    total_seconds = max(order.eta_minutes * SIM_SECONDS_PER_MIN, 20)
    return (datetime.utcnow() - order.created_at).total_seconds() / total_seconds


def refresh_status(db: Session, order: models.Order) -> str:
    """The simulator: the status moves forward with time. Cancelled and delivered orders stay as they are."""
    if order.status in ("CANCELLED", "DELIVERED"):
        return order.status
    frac = progress(order)
    new_status = "PLACED"
    for threshold, name in STAGES:
        if frac >= threshold:
            new_status = name
    if FLOW.index(new_status) > FLOW.index(order.status):
        order.status = new_status
        db.commit()
    return order.status


def order_out(db: Session, order: models.Order) -> dict:
    status = refresh_status(db, order)
    restaurant = db.get(models.Restaurant, order.restaurant_id)
    items = db.query(models.OrderItem).filter(models.OrderItem.order_id == order.id).all()
    if status in ("DELIVERED", "CANCELLED"):
        remaining = 0
    else:
        remaining = max(0, math.ceil(order.eta_minutes * (1 - min(progress(order), 1.0))))
    return {
        "order_id": order.id,
        "status": status,
        "restaurant": {"id": restaurant.id, "name": restaurant.name},
        "items": [{"dish_id": i.dish_id, "name": i.name, "price": i.price, "quantity": i.quantity} for i in items],
        "total": order.total,
        "eta_minutes": order.eta_minutes,
        "eta_remaining_minutes": remaining,
        "can_cancel": status in CANCELLABLE,
        "placed_at": order.created_at.isoformat() + "Z",
        "status_flow": FLOW,
    }


def get_user_order(db: Session, user: models.User, order_id: int) -> models.Order:
    order = (
        db.query(models.Order)
        .filter(models.Order.id == order_id, models.Order.user_id == user.id)   # only your own orders
        .first()
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/orders/preview")
def preview_order(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Step 1 of ordering: shows the cart and returns a confirmation id that expires."""
    cart, restaurant, dishes = checked_cart(db, user)
    eta = order_eta(user, restaurant, dishes)
    expires_at = datetime.utcnow() + timedelta(minutes=CONFIRMATION_MINUTES)
    conf = models.Confirmation(
        id=uuid.uuid4().hex,
        user_id=user.id,
        restaurant_id=restaurant.id,
        items={"lines": cart["items"], "signature": cart_signature(cart), "eta_minutes": eta},
        total=cart["total"],
        expires_at=expires_at,
        used=False,
    )
    db.add(conf)
    db.commit()
    high = cart["total"] > HIGH_VALUE_LIMIT
    return {
        "confirmation_id": conf.id,
        "expires_at": expires_at.isoformat() + "Z",
        "expires_in_seconds": CONFIRMATION_MINUTES * 60,
        "restaurant": {"id": restaurant.id, "name": restaurant.name},
        "items": cart["items"],
        "total": cart["total"],
        "eta_minutes": eta,
        "delivery_address": user.address or user.city or "not set",
        "budget": user.budget,
        "over_budget": cart["total"] > (user.budget or 0),
        "requires_high_value_confirmation": high,
        "next_step": (
            f"Total is above Rs {HIGH_VALUE_LIMIT}. Ask the user again, then call place order with confirm_high_value=true."
            if high else "Show this to the user. Place the order only after they say yes."
        ),
    }


@router.post("/orders")
def place_order(body: PlaceIn, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Step 2: works only with a valid, unused, unexpired confirmation id from preview."""
    conf = (
        db.query(models.Confirmation)
        .filter(models.Confirmation.id == body.confirmation_id, models.Confirmation.user_id == user.id)
        .with_for_update()
        .first()
    )
    if conf is None:
        raise HTTPException(status_code=400, detail="Invalid confirmation id. Call preview order first.")
    if conf.used:
        raise HTTPException(status_code=400, detail="This confirmation id was already used. Call preview order again.")
    if conf.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="This confirmation id has expired. Call preview order again.")

    cart, restaurant, dishes = checked_cart(db, user)          # safety rules again, at the moment of ordering
    if cart_signature(cart) != conf.items["signature"]:
        raise HTTPException(status_code=409, detail="Your cart changed after the preview. Call preview order again.")
    if cart["total"] > HIGH_VALUE_LIMIT and not body.confirm_high_value:
        raise HTTPException(
            status_code=400,
            detail=f"Total Rs {cart['total']} is above Rs {HIGH_VALUE_LIMIT}. Ask the user again, then send confirm_high_value=true.",
        )

    order = models.Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total=cart["total"],
        eta_minutes=conf.items["eta_minutes"],
        created_at=datetime.utcnow(),
    )
    db.add(order)
    db.flush()
    for line in cart["items"]:
        db.add(models.OrderItem(
            order_id=order.id, dish_id=line["dish_id"], name=line["name"],
            price=line["price"], quantity=line["quantity"],
        ))
    conf.used = True
    db.query(models.CartItem).filter(models.CartItem.user_id == user.id).delete()
    db.commit()
    db.refresh(order)
    return order_out(db, order)


@router.get("/orders")
def list_orders(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = (
        db.query(models.Order)
        .filter(models.Order.user_id == user.id)
        .order_by(models.Order.id.desc())
        .limit(20)
        .all()
    )
    return {"count": len(orders), "orders": [order_out(db, o) for o in orders]}


@router.get("/orders/{order_id}")
def track_order(order_id: int, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return order_out(db, get_user_order(db, user, order_id))


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = get_user_order(db, user, order_id)
    status = refresh_status(db, order)
    if status not in CANCELLABLE:
        raise HTTPException(status_code=400, detail=f"This order is {status} and can no longer be cancelled")
    order.status = "CANCELLED"
    db.commit()
    return order_out(db, order)