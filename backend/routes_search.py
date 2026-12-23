from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
from auth import get_current_user, get_db
from eta import delivery_eta, travel_minutes

router = APIRouter()


@router.get("/restaurants")
def search_restaurants(
    q: Optional[str] = None,
    cuisine: Optional[str] = None,
    veg: Optional[bool] = None,
    max_price: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_eta: Optional[int] = None,
    open_only: bool = False,
    city: Optional[str] = None,
    limit: int = 20,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search restaurants. Filters: name, cuisine, veg, dish price, rating, delivery ETA, open now."""
    search_city = city or user.city

    # Step 1: per restaurant, find the dishes that match the dish filters.
    dq = db.query(
        models.Dish.restaurant_id.label("rid"),
        func.count(models.Dish.id).label("n"),
        func.avg(models.Dish.prep_minutes).label("prep"),
        func.min(models.Dish.price).label("min_price"),
    )
    if veg:
        dq = dq.filter(models.Dish.veg_type == "veg")
    if max_price is not None:
        dq = dq.filter(models.Dish.price <= max_price)
    stats = {row.rid: row for row in dq.group_by(models.Dish.restaurant_id).all()}

    # Step 2: filter the restaurants themselves.
    rq = db.query(models.Restaurant)
    if search_city:
        rq = rq.filter(func.lower(models.Restaurant.city) == search_city.lower())
    if q:
        rq = rq.filter(func.lower(models.Restaurant.name).contains(q.lower()))
    if cuisine:
        rq = rq.filter(func.lower(models.Restaurant.cuisine).contains(cuisine.lower()))
    if min_rating is not None:
        rq = rq.filter(models.Restaurant.rating >= min_rating)
    if open_only:
        rq = rq.filter(models.Restaurant.is_open == True)  # noqa: E712

    # Step 3: add the delivery ETA and apply the ETA filter.
    results = []
    for r in rq.all():
        s = stats.get(r.id)
        if s is None:
            continue  # no dish in this restaurant matches the dish filters
        travel = travel_minutes(user.lat, user.lng, r.lat, r.lng)
        eta = delivery_eta(round(s.prep or 0), travel)
        if max_eta is not None and eta > max_eta:
            continue
        results.append({
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": r.is_open,
            "open_hours": r.open_hours,
            "matching_dishes": s.n,
            "cheapest_matching_dish": s.min_price,
            "eta_minutes": eta,
        })

    results.sort(key=lambda x: (-(x["rating"] or 0), x["eta_minutes"]))
    return {"count": len(results), "restaurants": results[:limit]}