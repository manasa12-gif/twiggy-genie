import uuid
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
from agent import run_genie_turn
from auth import create_token, get_current_user, get_db, hash_password, verify_password
from database import Base, engine
from mcp_server import mcp
from routes_cart import router as cart_router
from routes_orders import router as orders_router
from routes_search import router as search_router

Base.metadata.create_all(engine)

mcp.settings.streamable_http_path = "/"
if hasattr(mcp.settings, "transport_security") and mcp.settings.transport_security is not None:
    mcp.settings.transport_security.enable_dns_rebinding_protection = False
    # Or, to keep protection enabled, add your Render host:
    # mcp.settings.transport_security.allowed_hosts.append("twiggy-genie-api-gbql.onrender.com")
    # mcp.settings.transport_security.allowed_hosts.append("twiggy-genie-api-gbql.onrender.com:*")

mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if hasattr(mcp, "session_manager") and mcp.session_manager is not None:
        async with mcp.session_manager.run():
            yield
    else:
        async with mcp_app.router.lifespan_context(mcp_app):
            yield


app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search_router)
app.include_router(cart_router)
app.include_router(orders_router)

VALID_DIETS = {"veg", "jain", "eggetarian", "nonveg"}


class SignupIn(BaseModel):
    email: str
    password: str
    address: str = ""
    city: str = ""
    diet: str = "veg"
    allergens: List[str] = []
    budget: int = 500


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileIn(BaseModel):
    address: Optional[str] = None
    city: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: Optional[str] = None
    allergens: Optional[List[str]] = None
    budget: Optional[int] = None


class EvalProfileIn(BaseModel):
    diet: str = "veg"
    allergens: List[str] = []
    city: str = ""
    budget: int = 500


def clean_diet(diet: str) -> str:
    d = (diet or "veg").lower().replace("-", "").replace(" ", "")
    if d not in VALID_DIETS:
        raise HTTPException(status_code=400, detail="diet must be one of: veg, jain, eggetarian, nonveg")
    return d


def clean_allergens(allergens) -> list:
    return sorted({a.strip().lower() for a in (allergens or []) if a.strip()})


def fill_location(db: Session, user: models.User):
    """If the user has a city but no coordinates, use the average position of that city's restaurants."""
    if user.lat is None and user.city:
        row = (
            db.query(func.avg(models.Restaurant.lat), func.avg(models.Restaurant.lng))
            .filter(func.lower(models.Restaurant.city) == user.city.lower())
            .first()
        )
        if row and row[0] is not None:
            user.lat, user.lng = float(row[0]), float(row[1])


def user_out(u: models.User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "address": u.address,
        "city": u.city,
        "lat": u.lat,
        "lng": u.lng,
        "diet": u.diet,
        "allergens": u.allergens,
        "budget": u.budget,
    }


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/signup")
def signup(body: SignupIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Enter a valid email")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if db.query(models.User).filter_by(email=email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = models.User(
        email=email,
        password_hash=hash_password(body.password),
        address=body.address,
        city=body.city,
        diet=clean_diet(body.diet),
        allergens=clean_allergens(body.allergens),
        budget=body.budget,
    )
    fill_location(db, user)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id), "user": user_out(user)}


@app.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(email=body.email.strip().lower()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return {"token": create_token(user.id), "user": user_out(user)}


@app.get("/me")
def get_me(user: models.User = Depends(get_current_user)):
    return user_out(user)


@app.put("/me")
def update_me(body: ProfileIn, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.address is not None:
        user.address = body.address
    if body.city is not None:
        user.city = body.city
        user.lat, user.lng = None, None
    if body.lat is not None and body.lng is not None:
        user.lat, user.lng = body.lat, body.lng
    if body.diet is not None:
        user.diet = clean_diet(body.diet)
    if body.allergens is not None:
        user.allergens = clean_allergens(body.allergens)
    if body.budget is not None:
        user.budget = body.budget
    fill_location(db, user)
    db.commit()
    db.refresh(user)
    return user_out(user)


@app.post("/api/eval/token")
def eval_token(body: EvalProfileIn, db: Session = Depends(get_db)):
    """Used by the automated tests: creates a fresh user with the given profile and returns a token."""
    user = models.User(
        email=f"eval-{uuid.uuid4().hex[:12]}@test.local",
        password_hash=hash_password(uuid.uuid4().hex),
        city=body.city,
        diet=clean_diet(body.diet),
        allergens=clean_allergens(body.allergens),
        budget=body.budget,
    )
    fill_location(db, user)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id)}


@app.get("/restaurants")
def list_restaurants(
    city: Optional[str] = None,
    q: Optional[str] = None,
    cuisine: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Restaurant)
    if city:
        query = query.filter(func.lower(models.Restaurant.city).contains(city.strip().lower()))
    if cuisine:
        query = query.filter(func.lower(models.Restaurant.cuisine).contains(cuisine.strip().lower()))
    if q:
        term = f"%{q.strip().lower()}%"
        query = query.filter(
            func.lower(models.Restaurant.name).like(term)
            | func.lower(models.Restaurant.cuisine).like(term)
        )
    rows = query.order_by(models.Restaurant.name).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "city": getattr(r, "city", ""),
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": r.is_open,
            "open_hours": r.open_hours,
        }
        for r in rows
    ]


class ChatIn(BaseModel):
    message: str
    history: List[dict] = []


@app.post("/chat")
def chat_with_genie(body: ChatIn, user: models.User = Depends(get_current_user)):
    token = create_token(user.id)
    return run_genie_turn(message=body.message, token=token, history=body.history)


app.mount("/mcp", mcp_app)