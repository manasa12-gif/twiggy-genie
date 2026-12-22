from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, ForeignKey, DateTime
from database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    address = Column(String, default="")
    city = Column(String, default="")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    diet = Column(String, default="veg")        # veg, jain, eggetarian, nonveg
    allergens = Column(JSON, default=list)      # ["peanut", "dairy"]
    budget = Column(Integer, default=500)


class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True)       # R001...
    name = Column(String)
    city = Column(String)
    cuisine = Column(String)
    description = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean)
    price_band = Column(Integer)


class Dish(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True)       # D0001...
    restaurant_id = Column(String, ForeignKey("restaurants.id"))
    name = Column(String)
    veg_type = Column(String)                   # veg, egg, nonveg
    jain_friendly = Column(Boolean)
    spice_level = Column(Integer)
    allergens = Column(JSON, default=list)
    price = Column(Integer)
    prep_minutes = Column(Integer)
    rating = Column(Float)


class CartItem(Base):
    __tablename__ = "cart_items"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    dish_id = Column(String, ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, default=1)


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(String, ForeignKey("restaurants.id"))
    status = Column(String, default="PLACED")
    total = Column(Integer)
    eta_minutes = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    dish_id = Column(String)
    name = Column(String)
    price = Column(Integer)
    quantity = Column(Integer)


class Confirmation(Base):
    __tablename__ = "confirmations"
    id = Column(String, primary_key=True)       # the confirmation id (uuid)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(String)
    items = Column(JSON)                        # snapshot of the cart
    total = Column(Integer)
    expires_at = Column(DateTime)
    used = Column(Boolean, default=False)