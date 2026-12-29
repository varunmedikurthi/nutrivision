"""Commands: `flask --app run init-db` and `flask --app run sweep-uploads`."""
import csv
from pathlib import Path
import click
from .extensions import db
from .models import FoodItem, MealRecord
from .services import images

CSV = Path(__file__).parent / "data" / "nutrition.csv"
FLOATS = {"calories_per_100g", "protein_per_100g", "carbohydrates_per_100g", "fat_per_100g", "fibre_per_100g", "serving_grams", "grams_per_cm2"}


def seed_foods():
    """Insert or refresh the nutrition table. Safe to run again: rows are matched on food_key."""
    have = {f.food_key: f for f in FoodItem.query}
    with open(CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        f = have.get(r["food_key"]) or FoodItem()
        for k, v in r.items():
            setattr(f, k, float(v) if k in FLOATS else v == "1" if k == "recognised" else v[:255])
        db.session.add(f)
    db.session.commit()
    return len(rows)


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Create the tables and load the nutrition data."""
        db.create_all()
        click.echo(f"Tables ready. {seed_foods()} foods loaded.")

    @app.cli.command("sweep-uploads")
    def sweep_uploads():
        """Delete photos that were analysed but never saved."""
        keep = {n for (n,) in db.session.query(MealRecord.image_path) if n}
        images.sweep(app.config["UPLOAD_FOLDER"], keep, app.config["ANALYSIS_TOKEN_AGE"])
