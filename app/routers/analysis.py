"""Photo analysis: recognise foods, classify a boxed area, estimate portions from a reference length."""
from typing import Annotated
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from PIL import Image
from sqlalchemy import select
from ..deps import CurrentUser, Db, RateLimit, sign, unsign
from ..models import FoodItem
from ..schemas import Portion, Region
from ..services import images
from ..services.nutrition import food_json, nutrients_for, total
from ..services.portion import SPREAD, from_reference

router = APIRouter(tags=["Food analysis"])
EXPIRED = "This analysis has expired. Analyse the photo again."


def finding_json(request, user, db, f, img):
    """One recognised food, with nutrition for the assumed serving."""
    foods = {x.food_key: x for x in db.scalars(select(FoodItem).where(FoodItem.food_key.in_([k for k, _ in f["top"]])))}
    food = foods[f["label"]]
    grams = round(food.serving_grams * f["count"], 1)
    return {"food": food_json(food), "confidence": round(f["confidence"], 4), "state": f["state"], "count": f["count"],
            "alternatives": [{"food": food_json(foods[k]), "confidence": round(p, 4)} for k, p in f["top"][1:5] if p >= .01],
            "boxes": [[round(float(v), 4) for v in b] for b in f.get("boxes", [f["box"]])],
            "weight": grams, "weight_source": "assumed", "nutrients": nutrients_for(food, grams),
            "proof": sign(request, "item", user, {"i": img, "f": food.food_id, "c": round(f["confidence"], 4), "a": round(f["area"], 5)})}


@router.post("/analyze-food", dependencies=[Depends(RateLimit(30))])
def analyze_food(request: Request, user: CurrentUser, db: Db, image: Annotated[UploadFile | None, File()] = None):
    state = request.app.state
    if image is not None and (image.size or 0) > state.settings.max_upload:
        raise HTTPException(413, f"That image is too large. The limit is {state.settings.max_upload // 2**20} MB.")
    im = images.read_upload(image)
    found, whole, unnamed = state.analyzer.analyze(im)
    name = images.store(im, state.settings.upload_folder)
    items = [finding_json(request, user, db, f, name) for f in found]
    result = "not_food" if not items and not unnamed else "unknown" if all(i["state"] == "unknown" for i in items) else "ok"
    return {"analysis": sign(request, "photo", user, {"i": name, "w": im.width, "h": im.height}), "state": result, "items": items,
            "unnamed": [finding_json(request, user, db, dict(f, count=1), name) for f in unnamed],
            "totals": total(i["nutrients"] for i in items), "heatmap": state.analyzer.recognizer.heatmap(whole)}


@router.post("/analyze-region", dependencies=[Depends(RateLimit(60))])
def analyze_region(data: Region, request: Request, user: CurrentUser, db: Db):
    photo = unsign(request, "photo", user, data.analysis)
    x1, y1, x2, y2 = data.box
    box = [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
    if box[2] - box[0] < .04 or box[3] - box[1] < .04:
        raise HTTPException(422, "Draw a bigger box around the food.")
    try:
        with Image.open(images.path_of(photo["i"], request.app.state.settings.upload_folder)) as f:
            im = f.convert("RGB")
    except (OSError, TypeError, AttributeError):
        raise HTTPException(400, EXPIRED) from None
    r = request.app.state.analyzer.region(im, box)
    return {"state": r["state"], "item": finding_json(request, user, db, r, photo["i"])}


@router.post("/estimate-portion")
def estimate_portion(data: Portion, request: Request, user: CurrentUser, db: Db):
    """Turn a reference object of known length into rough weights."""
    photo, out = unsign(request, "photo", user, data.analysis), []
    for r in data.items:
        p, food = unsign(request, "item", user, r.proof), db.get(FoodItem, r.food_id)
        if p["i"] != photo["i"] or not food:
            raise HTTPException(400, EXPIRED)
        try:
            grams, low, high = from_reference(p["a"], photo["w"], photo["h"], data.line, data.length_cm, food.grams_per_cm2)
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        out.append({"weight": grams, "low": low, "high": high})
    return {"items": out, "spread": SPREAD}
