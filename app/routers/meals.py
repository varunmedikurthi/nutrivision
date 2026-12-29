"""Meals, history and summaries. Every query is filtered by the logged-in user."""
import csv
import io
from datetime import date, timedelta
from typing import Annotated, Literal
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from ..deps import CurrentUser, Db, unsign
from ..models import MEAL_TYPES, FoodItem, MealItem, MealRecord
from ..schemas import ItemChange, NewMeal
from ..services import images
from ..services.nutrition import NUTRIENTS, food_json, item_json, meal_json, nutrients_for

router = APIRouter()
MealType = Literal["breakfast", "lunch", "snack", "dinner"]
GOALS = ("calorie_goal", "protein_goal", "carbohydrate_goal", "fat_goal", "fibre_goal")


def get_food(db, food_id):
    return db.get(FoodItem, food_id) or _fail(422, "Choose a food from the list.")


def _fail(code, message):
    raise HTTPException(code, message)


def own_meal(db, user, meal_id):
    return db.scalar(select(MealRecord).where(MealRecord.meal_id == meal_id, MealRecord.user_id == user.user_id)) or _fail(404, "Not found.")


@router.get("/foods", tags=["Foods"])
def foods(user: CurrentUser, db: Db, q: Annotated[str, Query(max_length=60)] = ""):
    query = select(FoodItem)
    for word in q.split():
        query = query.where(FoodItem.food_name.icontains(word, autoescape=True))
    rows = sorted(db.scalars(query), key=lambda f: (not f.food_name.lower().startswith(q.strip().lower()), f.food_name.lower()))
    return {"foods": [food_json(f) for f in rows]}


@router.post("/meals", status_code=201, tags=["Meals"])
def create_meal(data: NewMeal, request: Request, user: CurrentUser, db: Db):
    if data.date > date.today() + timedelta(days=1):  # one day of slack for time zones ahead of the server
        _fail(422, "The meal date cannot be in the future.")
    photo = unsign(request, "photo", user, data.analysis)["i"] if data.analysis else None
    meal = MealRecord(user_id=user.user_id, meal_date=data.date, meal_type=data.type, image_path=photo)
    for r in data.items:
        food = get_food(db, r.food_id)
        proof = unsign(request, "item", user, r.proof) if r.proof else None
        if proof and proof["i"] != photo:
            _fail(400, "This analysis has expired. Analyse the photo again.")
        grams = round(r.weight, 1)
        meal.items.append(MealItem(food=food, predicted_food_id=proof["f"] if proof else None, estimated_weight=grams, weight_source=r.weight_source,
                                   estimated_calories=nutrients_for(food, grams)["calories"], confidence_score=proof["c"] if proof else None))
    db.add(meal)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        _fail(409, "This photo is already saved as a meal.")
    return {"meal": meal_json(meal)}


def history_query(user, start=None, end=None, kind=None):
    q = select(MealRecord).where(MealRecord.user_id == user.user_id)
    if start:
        q = q.where(MealRecord.meal_date >= start)
    if end:
        q = q.where(MealRecord.meal_date <= end)
    if kind:
        q = q.where(MealRecord.meal_type == kind)
    return q


ORDER = (MealRecord.meal_date.desc(), MealRecord.meal_id.desc())


@router.get("/meal-history", tags=["Meals"])
def meal_history(user: CurrentUser, db: Db, start: Annotated[date | None, Query(alias="from")] = None, end: Annotated[date | None, Query(alias="to")] = None,
                 kind: Annotated[MealType | None, Query(alias="type")] = None, page: Annotated[int, Query(ge=1)] = 1, size: Annotated[int, Query(ge=1, le=50)] = 10):
    q = history_query(user, start, end, kind)
    count = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.options(selectinload(MealRecord.items)).order_by(*ORDER).limit(size).offset((page - 1) * size))
    return {"meals": [meal_json(m) for m in rows], "page": page, "pages": -(-count // size), "total": count}


@router.get("/meals/{meal_id}", tags=["Meals"])
def one_meal(meal_id: int, user: CurrentUser, db: Db):
    return {"meal": meal_json(own_meal(db, user, meal_id))}


@router.get("/meals/{meal_id}/image", tags=["Meals"])
def meal_image(meal_id: int, request: Request, user: CurrentUser, db: Db):
    path = images.path_of(own_meal(db, user, meal_id).image_path, request.app.state.settings.upload_folder)
    return FileResponse(path, media_type="image/jpeg") if images.exists(path) else _fail(404, "Not found.")


@router.delete("/meals/{meal_id}", tags=["Meals"])
def delete_meal(meal_id: int, request: Request, user: CurrentUser, db: Db):
    meal = own_meal(db, user, meal_id)
    photo = meal.image_path
    db.delete(meal)
    db.commit()
    images.remove(photo, request.app.state.settings.upload_folder)
    return {"ok": True}


@router.put("/meal-items/{item_id}", tags=["Meals"])
def update_item(item_id: int, data: ItemChange, user: CurrentUser, db: Db):
    i = db.scalar(select(MealItem).join(MealRecord).where(MealItem.meal_item_id == item_id, MealRecord.user_id == user.user_id)) or _fail(404, "Not found.")
    if data.food_id is not None:
        i.food = get_food(db, data.food_id)
    if data.weight is not None:
        i.estimated_weight, i.weight_source = round(data.weight, 1), "manual"
    i.estimated_calories = nutrients_for(i.food, i.estimated_weight)["calories"]
    db.commit()
    return {"item": item_json(i), "meal": meal_json(i.meal)}


@router.get("/nutrition-summary", tags=["Summaries"])
def nutrition_summary(user: CurrentUser, db: Db, day: Annotated[date | None, Query(alias="date")] = None, days: Annotated[int, Query(ge=1, le=90)] = 7):
    end = day or date.today()
    start = end - timedelta(days=days - 1)
    mine = (MealRecord.user_id == user.user_id, MealRecord.meal_date.between(start, end))
    sums = [func.sum(MealItem.estimated_weight * getattr(FoodItem, f"{n}_per_100g") / 100).label(n) for n in NUTRIENTS]
    rows = db.execute(select(MealRecord.meal_date, MealRecord.meal_type, *sums).join(MealItem, MealItem.meal_id == MealRecord.meal_id)
                      .join(FoodItem, FoodItem.food_id == MealItem.food_id).where(*mine).group_by(MealRecord.meal_date, MealRecord.meal_type)).all()
    zero = dict.fromkeys(NUTRIENTS, 0.0)
    series = {start + timedelta(days=k): dict(zero) for k in range(days)}
    by_type = {t: dict(zero) for t in MEAL_TYPES}
    for r in rows:
        for n in NUTRIENTS:
            series[r.meal_date][n] += getattr(r, n)
            if r.meal_date == end:
                by_type[r.meal_type][n] += getattr(r, n)
    clean = lambda d: {k: round(v, 1) for k, v in d.items()}
    logged = [d for d in series.values() if d["calories"] > 0]
    energy = func.sum(MealItem.estimated_calories)
    top = db.execute(select(FoodItem.food_name, func.count().label("times"), energy.label("calories")).select_from(MealItem)
                     .join(MealRecord, MealRecord.meal_id == MealItem.meal_id).join(FoodItem, FoodItem.food_id == MealItem.food_id)
                     .where(*mine).group_by(FoodItem.food_id, FoodItem.food_name).order_by(energy.desc()).limit(6)).all()
    return {"date": end, "day": clean(series[end]), "by_meal_type": {k: clean(v) for k, v in by_type.items()},
            "days": [{"date": k, **clean(v)} for k, v in series.items()], "days_logged": len(logged),
            "average": clean({n: sum(d[n] for d in logged) / len(logged) if logged else 0 for n in NUTRIENTS}),
            "goals": {n: getattr(user, a) for n, a in zip(NUTRIENTS, GOALS)},
            "top_foods": [{"name": t.food_name, "times": t.times, "calories": round(t.calories)} for t in top]}


@router.get("/export.csv", tags=["Summaries"])
def export_csv(user: CurrentUser, db: Db):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["date", "meal", "food", "weight_g", "weight_source", *NUTRIENTS, "confidence"])
    for m in db.scalars(history_query(user).options(selectinload(MealRecord.items)).order_by(*ORDER)):
        for i in m.items:
            w.writerow([m.meal_date, m.meal_type, i.food.food_name, i.estimated_weight, i.weight_source, *nutrients_for(i.food, i.estimated_weight).values(),
                        "" if i.confidence_score is None else i.confidence_score])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=nutrivision-meals.csv"})
