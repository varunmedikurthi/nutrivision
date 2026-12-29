"""Database tables. database/schema.sql holds the same structure as plain MySQL."""
from datetime import datetime, timezone
from .extensions import db

MEAL_TYPES = ("breakfast", "lunch", "snack", "dinner")
WEIGHT_SOURCES = ("assumed", "reference", "manual")


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class User(db.Model):
    __tablename__ = "Users"
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(190), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    calorie_goal = db.Column(db.Integer, nullable=False, default=2000)
    protein_goal = db.Column(db.Integer, nullable=False, default=60)
    carbohydrate_goal = db.Column(db.Integer, nullable=False, default=275)
    fat_goal = db.Column(db.Integer, nullable=False, default=65)
    fibre_goal = db.Column(db.Integer, nullable=False, default=30)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    meals = db.relationship("MealRecord", back_populates="user", cascade="all, delete-orphan")


class FoodItem(db.Model):
    __tablename__ = "Food_Items"
    food_id = db.Column(db.Integer, primary_key=True)
    food_key = db.Column(db.String(60), nullable=False, unique=True)  # the label the model predicts
    food_name = db.Column(db.String(120), nullable=False, index=True)
    food_group = db.Column(db.String(40), nullable=False)
    diet = db.Column(db.String(10), nullable=False)
    calories_per_100g = db.Column(db.Float, nullable=False)
    protein_per_100g = db.Column(db.Float, nullable=False)
    carbohydrates_per_100g = db.Column(db.Float, nullable=False)
    fat_per_100g = db.Column(db.Float, nullable=False)
    fibre_per_100g = db.Column(db.Float, nullable=False)
    serving_label = db.Column(db.String(40), nullable=False)
    serving_grams = db.Column(db.Float, nullable=False)
    grams_per_cm2 = db.Column(db.Float, nullable=False)
    recognised = db.Column(db.Boolean, nullable=False, default=False)
    source = db.Column(db.String(80), nullable=False)
    source_ref = db.Column(db.String(255), nullable=False)


class MealRecord(db.Model):
    __tablename__ = "Meal_Records"
    meal_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("Users.user_id", ondelete="CASCADE"), nullable=False)
    meal_date = db.Column(db.Date, nullable=False)
    meal_type = db.Column(db.Enum(*MEAL_TYPES, name="meal_type"), nullable=False)
    image_path = db.Column(db.String(80))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    user = db.relationship("User", back_populates="meals")
    items = db.relationship("MealItem", back_populates="meal", cascade="all, delete-orphan", order_by="MealItem.meal_item_id")
    __table_args__ = (db.Index("ix_meal_user_date", "user_id", "meal_date"),)


class MealItem(db.Model):
    __tablename__ = "Meal_Items"
    meal_item_id = db.Column(db.Integer, primary_key=True)
    meal_id = db.Column(db.Integer, db.ForeignKey("Meal_Records.meal_id", ondelete="CASCADE"), nullable=False, index=True)
    food_id = db.Column(db.Integer, db.ForeignKey("Food_Items.food_id"), nullable=False)
    predicted_food_id = db.Column(db.Integer, db.ForeignKey("Food_Items.food_id"))  # what the model said, before correction
    estimated_weight = db.Column(db.Float, nullable=False)
    weight_source = db.Column(db.Enum(*WEIGHT_SOURCES, name="weight_source"), nullable=False, default="assumed")
    estimated_calories = db.Column(db.Float, nullable=False)
    confidence_score = db.Column(db.Float)  # NULL when the person added the food by hand
    meal = db.relationship("MealRecord", back_populates="items")
    food = db.relationship("FoodItem", foreign_keys=[food_id], lazy="joined")
    predicted_food = db.relationship("FoodItem", foreign_keys=[predicted_food_id])
