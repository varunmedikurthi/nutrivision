"""Database tables (SQLAlchemy). database/schema.sql holds the same structure as plain PostgreSQL."""
from datetime import date, datetime, timezone
from sqlalchemy import Enum, ForeignKey, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

MEAL_TYPES = ("breakfast", "lunch", "snack", "dinner")
WEIGHT_SOURCES = ("assumed", "reference", "manual")


class Base(DeclarativeBase):
    pass


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(190), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    calorie_goal: Mapped[int] = mapped_column(default=2000)
    protein_goal: Mapped[int] = mapped_column(default=60)
    carbohydrate_goal: Mapped[int] = mapped_column(default=275)
    fat_goal: Mapped[int] = mapped_column(default=65)
    fibre_goal: Mapped[int] = mapped_column(default=30)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    meals: Mapped[list["MealRecord"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class FoodItem(Base):
    __tablename__ = "food_items"
    food_id: Mapped[int] = mapped_column(primary_key=True)
    food_key: Mapped[str] = mapped_column(String(60), unique=True)  # the label the model predicts
    food_name: Mapped[str] = mapped_column(String(120), index=True)
    food_group: Mapped[str] = mapped_column(String(40))
    diet: Mapped[str] = mapped_column(String(10))
    calories_per_100g: Mapped[float]
    protein_per_100g: Mapped[float]
    carbohydrates_per_100g: Mapped[float]
    fat_per_100g: Mapped[float]
    fibre_per_100g: Mapped[float]
    serving_label: Mapped[str] = mapped_column(String(40))
    serving_grams: Mapped[float]
    grams_per_cm2: Mapped[float]
    recognised: Mapped[bool] = mapped_column(default=False)
    source: Mapped[str] = mapped_column(String(80))
    source_ref: Mapped[str] = mapped_column(String(255))


class MealRecord(Base):
    __tablename__ = "meal_records"
    meal_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    meal_date: Mapped[date]
    meal_type: Mapped[str] = mapped_column(Enum(*MEAL_TYPES, name="meal_type"))
    image_path: Mapped[str | None] = mapped_column(String(80), unique=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    user: Mapped[User] = relationship(back_populates="meals")
    items: Mapped[list["MealItem"]] = relationship(back_populates="meal", cascade="all, delete-orphan", order_by="MealItem.meal_item_id")
    __table_args__ = (Index("ix_meal_user_date", "user_id", "meal_date"),)


class MealItem(Base):
    __tablename__ = "meal_items"
    meal_item_id: Mapped[int] = mapped_column(primary_key=True)
    meal_id: Mapped[int] = mapped_column(ForeignKey("meal_records.meal_id", ondelete="CASCADE"), index=True)
    food_id: Mapped[int] = mapped_column(ForeignKey("food_items.food_id"))
    predicted_food_id: Mapped[int | None] = mapped_column(ForeignKey("food_items.food_id"))  # what the model said, before correction
    estimated_weight: Mapped[float]
    weight_source: Mapped[str] = mapped_column(Enum(*WEIGHT_SOURCES, name="weight_source"), default="assumed")
    estimated_calories: Mapped[float]
    confidence_score: Mapped[float | None]  # NULL when the person added the food by hand
    meal: Mapped[MealRecord] = relationship(back_populates="items")
    food: Mapped[FoodItem] = relationship(foreign_keys=[food_id], lazy="joined")
    predicted_food: Mapped[FoodItem | None] = relationship(foreign_keys=[predicted_food_id])
