import json
from pathlib import Path
from database import engine, SessionLocal, Base
import models

BASE = Path(__file__).resolve().parent.parent   # the repo root, where the JSON files are


def seed():
    Base.metadata.create_all(engine)
    db = SessionLocal()
    db.query(models.Dish).delete()
    db.query(models.Restaurant).delete()

    restaurants = json.loads((BASE / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((BASE / "dishes.json").read_text(encoding="utf-8"))

    db.bulk_insert_mappings(models.Restaurant, restaurants)
    db.bulk_insert_mappings(models.Dish, dishes)
    db.commit()

    print("restaurants:", db.query(models.Restaurant).count())
    print("dishes:", db.query(models.Dish).count())
    db.close()


if __name__ == "__main__":
    seed()