"""Create the tables and load the nutrition data:  python -m app.seed"""
import csv
from pathlib import Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from .models import Base, FoodItem

CSV = Path(__file__).parent / "data" / "nutrition.csv"
FLOATS = {"calories_per_100g", "protein_per_100g", "carbohydrates_per_100g", "fat_per_100g", "fibre_per_100g", "serving_grams", "grams_per_cm2"}


def seed_foods(db):
    """Insert or refresh the nutrition table. Safe to run again: rows are matched on food_key."""
    have = {f.food_key: f for f in db.scalars(select(FoodItem))}
    with open(CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        f = have.get(r["food_key"]) or FoodItem()
        for k, v in r.items():
            setattr(f, k, float(v) if k in FLOATS else v == "1" if k == "recognised" else v[:255])
        db.add(f)
    db.commit()
    return len(rows)


if __name__ == "__main__":
    from .config import Settings
    engine = create_engine(Settings().database_url)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        print(f"Tables ready. {seed_foods(session)} foods loaded.")
