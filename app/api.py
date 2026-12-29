"""REST API: analysis, meals and summaries. Every meal query is filtered by the logged-in user."""
import csv
import io
import math
from datetime import date, timedelta
from flask import Blueprint, Response, abort, current_app, g, jsonify, request, send_file
from itsdangerous import BadSignature, URLSafeTimedSerializer
from PIL import Image
from sqlalchemy import func
from sqlalchemy.orm import selectinload
from .auth import body, login_required
from .extensions import db, limiter
from .models import MEAL_TYPES, WEIGHT_SOURCES, FoodItem, MealItem, MealRecord
from .services import images
from .services.analysis import Analyzer
from .services.nutrition import NUTRIENTS, food_json, item_json, meal_json, nutrients_for, total
from .services.portion import SPREAD, from_reference
from .services.recognizer import ModelUnavailable

api = Blueprint("api", __name__)
MAX_ITEMS = 25


# ---- helpers ---------------------------------------------------------------------------------------------------
def analyzer():
    app = current_app._get_current_object()
    if "analyzer" not in app.extensions:
        app.extensions["analyzer"] = Analyzer(app.config["MODEL_FOLDER"])
    return app.extensions["analyzer"]


def sign(kind, data):
    return URLSafeTimedSerializer(current_app.secret_key, salt=kind).dumps({**data, "u": g.user.user_id})


def unsign(kind, token):
    """Read back something this server signed for this user. Confidence scores cannot be made up by the client."""
    try:
        d = URLSafeTimedSerializer(current_app.secret_key, salt=kind).loads(str(token), max_age=current_app.config["ANALYSIS_TOKEN_AGE"])
    except BadSignature:
        abort(400, "This analysis has expired. Analyse the photo again.")
    if d.get("u") != g.user.user_id:
        abort(400, "This analysis has expired. Analyse the photo again.")
    return d


def parse_date(value, default=None):
    if not value:
        return default or date.today()
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        abort(400, "Use dates in the form YYYY-MM-DD.")


def number(value, lo, hi, message):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        abort(422, message)
    return float(value)


def fractions(v, message):
    if not isinstance(v, list) or len(v) != 4 or not all(isinstance(a, (int, float)) and not isinstance(a, bool) and 0 <= a <= 1 for a in v):
        abort(422, message)
    return [float(a) for a in v]


def get_food(food_id):
    f = db.session.get(FoodItem, food_id) if isinstance(food_id, int) and not isinstance(food_id, bool) else None
    return f or abort(422, "Choose a food from the list.")


def own_meal(meal_id):
    return MealRecord.query.filter_by(meal_id=meal_id, user_id=g.user.user_id).first() or abort(404)


def weight(value):
    return round(number(value, 1, 5000, "Enter a weight from 1 to 5000 grams."), 1)


def finding_json(f, img):
    """One recognised food, with nutrition for the assumed serving."""
    foods = {x.food_key: x for x in FoodItem.query.filter(FoodItem.food_key.in_([k for k, _ in f["top"]]))}
    food = foods[f["label"]]
    grams = round(food.serving_grams * f["count"], 1)
    return {"food": food_json(food), "confidence": round(f["confidence"], 4), "state": f["state"], "count": f["count"],
            "alternatives": [{"food": food_json(foods[k]), "confidence": round(p, 4)} for k, p in f["top"][1:5] if p >= .01],
            "box": [round(float(v), 4) for v in f["box"]], "boxes": [[round(float(v), 4) for v in b] for b in f.get("boxes", [f["box"]])],
            "weight": grams, "weight_source": "assumed", "nutrients": nutrients_for(food, grams),
            "proof": sign("item", {"i": img, "f": food.food_id, "c": round(f["confidence"], 4), "a": round(f["area"], 5)})}


@api.errorhandler(images.BadImage)
def bad_image(e):
    return jsonify(error=str(e)), 422


@api.errorhandler(ModelUnavailable)
def no_model(e):
    return jsonify(error=str(e)), 503


# ---- analysis --------------------------------------------------------------------------------------------------
@api.post("/analyze-food")
@limiter.limit("30 per minute")
@login_required
def analyze_food():
    im = images.read_upload(request.files.get("image"))
    engine = analyzer()
    found, whole = engine.analyze(im)
    folder = current_app.config["UPLOAD_FOLDER"]
    name = images.store(im, folder)
    items = [finding_json(f, name) for f in found]
    state = "not_food" if not items else "unknown" if all(i["state"] == "unknown" for i in items) else "ok"
    return jsonify(analysis=sign("photo", {"i": name, "w": im.width, "h": im.height}), state=state, items=items,
                   totals=total(i["nutrients"] for i in items), heatmap=engine.recognizer.heatmap(whole), width=im.width, height=im.height)


@api.post("/analyze-region")
@limiter.limit("60 per minute")
@login_required
def analyze_region():
    d = body()
    photo = unsign("photo", d.get("analysis"))
    x1, y1, x2, y2 = fractions(d.get("box"), "Draw a box around one food.")
    box = [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
    if box[2] - box[0] < .04 or box[3] - box[1] < .04:
        abort(422, "Draw a bigger box around the food.")
    path = images.path_of(photo["i"], current_app.config["UPLOAD_FOLDER"])
    try:
        im = Image.open(path).convert("RGB")
    except (OSError, TypeError, AttributeError):
        abort(400, "This analysis has expired. Analyse the photo again.")
    r = analyzer().region(im, box)
    return jsonify(state=r["state"], item=finding_json(r, photo["i"]))


@api.post("/estimate-portion")
@login_required
def estimate_portion():
    """Turn a reference object of known length into rough weights."""
    d = body()
    photo = unsign("photo", d.get("analysis"))
    line = fractions(d.get("line"), "Draw a line across the reference object.")
    cm = number(d.get("length_cm"), 1, 100, "Enter the real length, from 1 to 100 cm.")
    rows = d.get("items")
    if not isinstance(rows, list) or not 0 < len(rows) <= MAX_ITEMS:
        abort(422, "There is no recognised food to estimate.")
    out = []
    for r in rows:
        if not isinstance(r, dict):
            abort(422, "There is no recognised food to estimate.")
        p, food = unsign("item", r.get("proof")), get_food(r.get("food_id"))
        if p["i"] != photo["i"]:
            abort(400, "This analysis has expired. Analyse the photo again.")
        try:
            grams, low, high = from_reference(p["a"], photo["w"], photo["h"], line, cm, food.grams_per_cm2)
        except ValueError as e:
            abort(422, str(e))
        out.append({"weight": grams, "low": low, "high": high})
    return jsonify(items=out, spread=SPREAD)


@api.get("/foods")
@login_required
def foods():
    q = (request.args.get("q") or "").strip()[:60]
    query = FoodItem.query
    for word in q.split():
        query = query.filter(FoodItem.food_name.ilike("%" + word.replace("\\", "").replace("%", r"\%").replace("_", r"\_") + "%", escape="\\"))
    rows = query.order_by(FoodItem.food_name).limit(300).all()
    rows.sort(key=lambda f: (not f.food_name.lower().startswith(q.lower()), f.food_name.lower()))
    return jsonify(foods=[food_json(f) for f in rows])


# ---- meals -----------------------------------------------------------------------------------------------------
@api.post("/meals")
@login_required
def create_meal():
    d = body()
    kind, day, rows = d.get("type"), parse_date(d.get("date")), d.get("items")
    if kind not in MEAL_TYPES:
        abort(422, "Choose breakfast, lunch, snack or dinner.")
    if day > date.today() + timedelta(days=1):  # one day of slack for time zones ahead of the server
        abort(422, "The meal date cannot be in the future.")
    if not isinstance(rows, list) or not rows:
        abort(422, "Add at least one food before saving.")
    if len(rows) > MAX_ITEMS:
        abort(422, f"A meal can hold up to {MAX_ITEMS} foods.")
    photo = unsign("photo", d["analysis"])["i"] if d.get("analysis") else None
    if photo and MealRecord.query.filter_by(image_path=photo).first():
        abort(409, "This photo is already saved as a meal.")
    meal = MealRecord(user_id=g.user.user_id, meal_date=day, meal_type=kind, image_path=photo)
    for r in rows:
        if not isinstance(r, dict):
            abort(422, "Add at least one food before saving.")
        food, grams = get_food(r.get("food_id")), weight(r.get("weight"))
        proof = unsign("item", r["proof"]) if r.get("proof") else None
        if proof and proof["i"] != photo:
            abort(400, "This analysis has expired. Analyse the photo again.")
        meal.items.append(MealItem(food_id=food.food_id, predicted_food_id=proof["f"] if proof else None, estimated_weight=grams,
                                   weight_source=r["weight_source"] if r.get("weight_source") in WEIGHT_SOURCES else "manual",
                                   estimated_calories=nutrients_for(food, grams)["calories"], confidence_score=proof["c"] if proof else None))
    db.session.add(meal)
    db.session.commit()
    return jsonify(meal=meal_json(meal)), 201


def history_query():
    q = MealRecord.query.filter_by(user_id=g.user.user_id)
    if a := request.args.get("from"):
        q = q.filter(MealRecord.meal_date >= parse_date(a))
    if b := request.args.get("to"):
        q = q.filter(MealRecord.meal_date <= parse_date(b))
    if (t := request.args.get("type")) in MEAL_TYPES:
        q = q.filter_by(meal_type=t)
    return q.options(selectinload(MealRecord.items)).order_by(MealRecord.meal_date.desc(), MealRecord.meal_id.desc())


@api.get("/meal-history")
@login_required
def meal_history():
    page = max(request.args.get("page", 1, int), 1)
    size = min(max(request.args.get("size", 10, int), 1), 50)
    p = history_query().paginate(page=page, per_page=size, error_out=False)
    return jsonify(meals=[meal_json(m) for m in p.items], page=page, pages=p.pages, total=p.total)


@api.get("/meals/<int:meal_id>")
@login_required
def one_meal(meal_id):
    return jsonify(meal=meal_json(own_meal(meal_id)))


@api.get("/meals/<int:meal_id>/image")
@login_required
def meal_image(meal_id):
    path = images.path_of(own_meal(meal_id).image_path, current_app.config["UPLOAD_FOLDER"])
    try:
        return send_file(path, mimetype="image/jpeg")
    except (OSError, TypeError):
        abort(404)


@api.delete("/meals/<int:meal_id>")
@login_required
def delete_meal(meal_id):
    m = own_meal(meal_id)
    photo = m.image_path
    db.session.delete(m)
    db.session.commit()
    images.remove(photo, current_app.config["UPLOAD_FOLDER"])
    return jsonify(ok=True)


@api.put("/meal-items/<int:item_id>")
@login_required
def update_item(item_id):
    i = MealItem.query.join(MealRecord).filter(MealItem.meal_item_id == item_id, MealRecord.user_id == g.user.user_id).first() or abort(404)
    d = body()
    food = get_food(d["food_id"]) if "food_id" in d else i.food
    if "weight" in d:
        i.estimated_weight, i.weight_source = weight(d["weight"]), "manual"
    i.food = food
    i.estimated_calories = nutrients_for(food, i.estimated_weight)["calories"]
    db.session.commit()
    return jsonify(item=item_json(i), meal=meal_json(i.meal))


# ---- summaries -------------------------------------------------------------------------------------------------
@api.get("/nutrition-summary")
@login_required
def nutrition_summary():
    end = parse_date(request.args.get("date"))
    days = min(max(request.args.get("days", 7, int), 1), 90)
    start = end - timedelta(days=days - 1)
    sums = [func.sum(MealItem.estimated_weight * getattr(FoodItem, f"{n}_per_100g") / 100).label(n) for n in NUTRIENTS]
    base = (db.session.query(MealRecord.meal_date, MealRecord.meal_type, *sums)
            .join(MealItem, MealItem.meal_id == MealRecord.meal_id).join(FoodItem, FoodItem.food_id == MealItem.food_id)
            .filter(MealRecord.user_id == g.user.user_id, MealRecord.meal_date.between(start, end))
            .group_by(MealRecord.meal_date, MealRecord.meal_type).all())
    zero = dict.fromkeys(NUTRIENTS, 0.0)
    series = {start + timedelta(days=k): dict(zero) for k in range(days)}
    by_type = {t: dict(zero) for t in MEAL_TYPES}
    for r in base:
        for n in NUTRIENTS:
            series[r.meal_date][n] += getattr(r, n)
            if r.meal_date == end:
                by_type[r.meal_type][n] += getattr(r, n)
    clean = lambda d: {k: round(v, 1) for k, v in d.items()}
    logged = [d for d in series.values() if d["calories"] > 0]
    top = (db.session.query(FoodItem.food_name, func.count().label("times"), func.sum(MealItem.estimated_calories).label("calories"))
           .select_from(MealItem).join(MealRecord, MealRecord.meal_id == MealItem.meal_id).join(FoodItem, FoodItem.food_id == MealItem.food_id)
           .filter(MealRecord.user_id == g.user.user_id, MealRecord.meal_date.between(start, end))
           .group_by(FoodItem.food_id, FoodItem.food_name).order_by(func.sum(MealItem.estimated_calories).desc()).limit(6).all())
    return jsonify(date=end.isoformat(), day=clean(series[end]), by_meal_type={k: clean(v) for k, v in by_type.items()},
                   days=[{"date": k.isoformat(), **clean(v)} for k, v in series.items()], days_logged=len(logged),
                   average=clean({n: sum(d[n] for d in logged) / len(logged) if logged else 0 for n in NUTRIENTS}),
                   goals={n: getattr(g.user, a) for n, a in zip(NUTRIENTS, ("calorie_goal", "protein_goal", "carbohydrate_goal", "fat_goal", "fibre_goal"))},
                   top_foods=[{"name": t.food_name, "times": t.times, "calories": round(t.calories)} for t in top])


@api.get("/export.csv")
@login_required
def export_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["date", "meal", "food", "weight_g", "weight_source", *NUTRIENTS, "confidence"])
    for m in history_query():
        for i in m.items:
            n = nutrients_for(i.food, i.estimated_weight)
            w.writerow([m.meal_date, m.meal_type, i.food.food_name, i.estimated_weight, i.weight_source, *n.values(), i.confidence_score if i.confidence_score is not None else ""])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=nutrivision-meals.csv"})
