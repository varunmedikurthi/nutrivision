from datetime import date, timedelta
import pytest
from sqlalchemy import func, select
from app.models import FoodItem, MealItem
from app.services.nutrition import nutrients_for

TODAY = date.today().isoformat()


IDS = {}


@pytest.fixture(autouse=True)
def load_ids(db):
    IDS.update({f.food_key: f.food_id for f in db.scalars(select(FoodItem))})


def fid(key):
    return IDS[key]


def save(b, items, **k):
    return b.call("POST", "/meals", json={"type": "lunch", "date": TODAY, "items": items, **k})


def test_formula_from_the_specification():
    food = FoodItem(calories_per_100g=130, protein_per_100g=2.7, carbohydrates_per_100g=28, fat_per_100g=.3, fibre_per_100g=.4)
    assert nutrients_for(food, 200)["calories"] == 260


def test_nutrition_table_is_plausible(db):
    foods = db.scalars(select(FoodItem)).all()
    assert len(foods) > 150
    for f in foods:
        energy = 4 * f.protein_per_100g + 4 * f.carbohydrates_per_100g + 9 * f.fat_per_100g
        assert 0 < f.calories_per_100g < 700 and f.serving_grams > 0 and f.source_ref, f.food_key
        assert abs(energy - f.calories_per_100g) <= max(30, .2 * f.calories_per_100g), f.food_key


def test_save_history_summary(user):
    r = save(user, [{"food_id": fid("white_rice"), "weight": 200}, {"food_id": fid("dal_tadka"), "weight": 100}])
    assert r.status_code == 201
    m = r.json()["meal"]
    assert m["totals"]["calories"] == pytest.approx(258 + 99.7, abs=.5)
    h = user.call("GET", "/meal-history").json()
    assert h["total"] == 1 and len(h["meals"][0]["items"]) == 2
    s = user.call("GET", f"/nutrition-summary?days=7&date={TODAY}").json()
    assert s["day"]["calories"] == pytest.approx(357.7, abs=.5) and len(s["days"]) == 7 and s["days_logged"] == 1
    assert s["by_meal_type"]["lunch"]["calories"] == s["day"]["calories"] and s["top_foods"][0]["name"].startswith("White rice")


@pytest.mark.parametrize("w", [0, -1, 5001, "200", None, True, "NaN"])
def test_bad_weight(user, w):
    assert save(user, [{"food_id": fid("idli"), "weight": w}]).status_code == 422


def test_bad_meals(user):
    ok = [{"food_id": fid("idli"), "weight": 80}]
    assert save(user, []).status_code == 422
    assert save(user, [{"food_id": 99999, "weight": 80}]).status_code == 422
    assert save(user, ["x"]).status_code == 422
    assert save(user, ok, type="brunch").status_code == 422
    assert save(user, ok, date="29-12-2026").status_code == 422
    assert save(user, ok, date=(date.today() + timedelta(days=5)).isoformat()).status_code == 422
    assert save(user, ok * 26).status_code == 422
    assert save(user, ok, analysis="forged").status_code == 400
    assert save(user, [{**ok[0], "proof": "forged"}]).status_code == 400
    assert user.call("GET", "/meal-history").json()["total"] == 0


def test_edit_recalculates(user, db):
    m = save(user, [{"food_id": fid("idli"), "weight": 100}]).json()["meal"]
    r = user.call("PUT", f"/meal-items/{m['items'][0]['meal_item_id']}", json={"food_id": fid("samosa"), "weight": 50}).json()
    assert r["item"]["nutrients"]["calories"] == 155 and r["item"]["weight_source"] == "manual"
    assert db.scalars(select(MealItem)).one().estimated_calories == 155


def test_users_cannot_touch_each_others_meals(user, other, db):
    m = save(user, [{"food_id": fid("idli"), "weight": 100}]).json()["meal"]
    i = m["items"][0]["meal_item_id"]
    assert other.call("GET", f"/meals/{m['meal_id']}").status_code == 404
    assert other.call("GET", f"/meals/{m['meal_id']}/image").status_code == 404
    assert other.call("DELETE", f"/meals/{m['meal_id']}").status_code == 404
    assert other.call("PUT", f"/meal-items/{i}", json={"weight": 5}).status_code == 404
    assert other.call("GET", "/meal-history").json()["total"] == 0
    assert "Idli" not in other.call("GET", "/export.csv").text
    assert user.call("DELETE", f"/meals/{m['meal_id']}").status_code == 200
    assert db.scalar(select(func.count()).select_from(MealItem)) == 0


def test_food_search_escapes_wildcards(user):
    assert user.call("GET", "/foods?q=%25").json()["foods"] == []
    assert [f["name"] for f in user.call("GET", "/foods?q=paneer").json()["foods"]][0].startswith("Paneer")


def test_history_filters_and_paging(user):
    for k in range(12):
        save(user, [{"food_id": fid("idli"), "weight": 80}], date=(date.today() - timedelta(days=k)).isoformat(), type="breakfast" if k % 2 else "dinner")
    h = user.call("GET", "/meal-history?size=5&page=3").json()
    assert h["total"] == 12 and h["pages"] == 3 and len(h["meals"]) == 2
    assert user.call("GET", "/meal-history?type=dinner").json()["total"] == 6
    assert user.call("GET", f"/meal-history?from={TODAY}").json()["total"] == 1
