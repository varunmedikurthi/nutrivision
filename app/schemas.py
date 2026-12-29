"""Request bodies. FastAPI checks every request against these before any of our code runs."""
import math
import re
from datetime import date
from typing import Annotated, Literal
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field, StrictInt

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s.]{2,}$")
MAX_ITEMS = 25


def number(lo, hi, message):
    def check(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(message)
        return float(v)
    return Annotated[float, BeforeValidator(check)]


def text(check):
    return Annotated[str, BeforeValidator(lambda v: v if isinstance(v, str) else ""), AfterValidator(check)]


def _name(v):
    v = " ".join(v.split())
    if not 2 <= len(v) <= 80:
        raise ValueError("Enter your name, 2 to 80 characters.")
    return v


def _email(v):
    v = v.strip().lower()
    if len(v) > 190 or not EMAIL.match(v):
        raise ValueError("Enter a valid email address.")
    return v


def _new_password(v):
    if not 8 <= len(v) <= 128:
        raise ValueError("Use 8 to 128 characters.")
    if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
        raise ValueError("Include at least one letter and one number.")
    return v


def _box(message):
    def check(v):
        if not isinstance(v, list) or len(v) != 4 or not all(isinstance(a, (int, float)) and not isinstance(a, bool) and 0 <= a <= 1 for a in v):
            raise ValueError(message)
        return [float(a) for a in v]
    return Annotated[list[float], BeforeValidator(check)]



Weight = number(1, 5000, "Enter a weight from 1 to 5000 grams.")


class Register(BaseModel):
    name: text(_name) = Field("", validate_default=True)
    email: text(_email) = Field("", validate_default=True)
    password: text(_new_password) = Field("", validate_default=True)


class Login(BaseModel):
    email: str = Field("", max_length=300)
    password: str = Field("", max_length=300)


class DeleteAccount(BaseModel):
    password: str = Field("", max_length=300)


class Profile(BaseModel):
    name: text(_name) | None = None
    calorie_goal: number(800, 6000, "Enter a number from 800 to 6000.") = None
    protein_goal: number(10, 400, "Enter a number from 10 to 400.") = None
    carbohydrate_goal: number(20, 900, "Enter a number from 20 to 900.") = None
    fat_goal: number(10, 300, "Enter a number from 10 to 300.") = None
    fibre_goal: number(5, 100, "Enter a number from 5 to 100.") = None


class Region(BaseModel):
    analysis: str
    box: _box("Draw a box around one food.")


class PortionItem(BaseModel):
    proof: str
    food_id: StrictInt


class Portion(BaseModel):
    analysis: str
    line: _box("Draw a line across the reference object.")
    length_cm: number(1, 100, "Enter the real length, from 1 to 100 cm.")
    items: list[PortionItem] = Field(min_length=1, max_length=MAX_ITEMS)


class NewItem(BaseModel):
    food_id: StrictInt
    weight: Weight
    weight_source: Literal["assumed", "reference", "manual"] = "manual"
    proof: str | None = None


class NewMeal(BaseModel):
    type: Literal["breakfast", "lunch", "snack", "dinner"]
    date: date
    items: list[NewItem] = Field(min_length=1, max_length=MAX_ITEMS)
    analysis: str | None = None


class ItemChange(BaseModel):
    food_id: StrictInt | None = None
    weight: Weight = None
