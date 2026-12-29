"""HTML pages. They hold no meal data; each page loads it from the REST API."""
import json
import os
from flask import Blueprint, current_app, g, redirect, render_template, url_for
from .auth import login_required
from .extensions import db
from .models import FoodItem
from .services.nutrition import nutrients_for

pages = Blueprint("pages", __name__)
HERO = [("white_rice", 160), ("dal_tadka", 150), ("palak_paneer", 120), ("raita", 100), ("gulab_jamun", 50)]


@pages.get("/")
def home():
    if g.user:
        return redirect(url_for("pages.dashboard"))
    foods = {f.food_key: f for f in FoodItem.query.filter(FoodItem.food_key.in_([k for k, _ in HERO]))}
    plate = [{"key": k, "name": foods[k].food_name.split(" / ")[0].replace(" (cooked)", ""), "grams": w, **nutrients_for(foods[k], w)} for k, w in HERO if k in foods]
    return render_template("home.html", plate=plate, total=round(sum(p["calories"] for p in plate)),
                           count=db.session.query(FoodItem).filter_by(recognised=True).count(), report=report())


def report():
    try:
        with open(os.path.join(current_app.config["MODEL_FOLDER"], "metrics.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        return None


@pages.get("/how-it-works")
def how():
    foods = FoodItem.query.filter_by(recognised=True).order_by(FoodItem.food_group, FoodItem.food_name).all()
    groups = {}
    for f in foods:
        groups.setdefault(f.food_group, []).append(f.food_name)
    return render_template("how.html", report=report(), groups=groups, count=len(foods))


@pages.get("/login")
def login():
    return redirect(url_for("pages.dashboard")) if g.user else render_template("auth.html", mode="login")


@pages.get("/register")
def register():
    return redirect(url_for("pages.dashboard")) if g.user else render_template("auth.html", mode="register")


for _path, _name in (("/dashboard", "dashboard"), ("/analyse", "analyse"), ("/history", "history"), ("/nutrition", "nutrition"), ("/settings", "settings")):
    pages.add_url_rule(_path, _name, login_required(lambda _n=_name: render_template(f"{_n}.html")))
