"""Public information the pages need before login."""
import json
import os
from typing import Annotated
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from ..deps import Db, optional_user
from ..models import FoodItem, User
from ..services.nutrition import nutrients_for
from .auth import user_json

router = APIRouter(tags=["Site"])
HERO = [("white_rice", 160), ("dal_tadka", 150), ("palak_paneer", 120), ("raita", 100), ("gulab_jamun", 50)]


@router.get("/session")
def session(user: Annotated[User | None, Depends(optional_user)]):
    """Who is logged in, if anyone. Also sets the XSRF-TOKEN cookie."""
    return {"user": user_json(user) if user else None}


@router.get("/about")
def about(request: Request, db: Db):
    """Example plate, model accuracy and the list of recognised foods."""
    foods = {f.food_key: f for f in db.scalars(select(FoodItem).where(FoodItem.recognised).order_by(FoodItem.food_group, FoodItem.food_name))}
    groups = {}
    for f in foods.values():
        groups.setdefault(f.food_group, []).append(f.food_name)
    plate = [{"key": k, "name": foods[k].food_name.split(" / ")[0].replace(" (cooked)", ""), "grams": w, "calories": nutrients_for(foods[k], w)["calories"]} for k, w in HERO if k in foods]
    try:
        with open(os.path.join(request.app.state.settings.model_folder, "metrics.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        report = {k: m[k] for k in ("test_images", "accuracy", "top5_accuracy", "precision_macro", "recall_macro", "f1_macro", "groups")}
    except (OSError, KeyError, ValueError):
        report = None
    return {"count": len(foods), "plate": plate, "groups": [{"name": k, "foods": v} for k, v in groups.items()], "report": report}
