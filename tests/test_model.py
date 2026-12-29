"""These run the real trained model on real photos. No predictions are stubbed."""
from datetime import date
from pathlib import Path
import numpy as np
import pytest
from PIL import Image, ImageFilter
from sqlalchemy import select
from app.services.analysis import Analyzer
from app.services.detector import iou, nms
from app.models import FoodItem
from conftest import picture

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "tests" / "photos"
needs_model = pytest.mark.skipif(not (ROOT / "models" / "food_model.keras").exists(), reason="trained model not present")


@pytest.fixture(scope="module")
def engine():
    return Analyzer(str(ROOT / "models"))


def test_nms_removes_duplicates():
    b = np.array([[0, 0, .5, .5], [.02, 0, .5, .5], [.6, .6, 1, 1]])
    assert sorted(nms(b, np.array([.9, .8, .7]))) == [0, 2]


@needs_model
def test_overlapping_regions_count_once(engine):
    """Two looks at one dish become one entry, and a tray around three dishes is not counted as a dish."""
    engine.recognizer.load()
    n = len(engine.recognizer.classes)
    p = np.full((5, n), .001)
    for row, label in enumerate(("idli", "samosa", "samosa", "pizza", "jalebi")):
        p[row, engine.recognizer.classes.index(label)] = .9
    boxes = [[0, 0, 1, .9], [.05, .05, .3, .3], [.06, .05, .31, .3], [.4, .4, .6, .6], [.7, .1, .95, .35]]
    kept = engine.merge([np.array(b, float) for b in boxes], [.9, .8, .7, .6, .5], p)
    assert sorted(d["label"] for d in kept) == ["jalebi", "pizza", "samosa"]


@needs_model
def test_full_plate(engine):
    """Four dishes in one photo: all four places must be found, named or not."""
    names = ("pizza", "samosa", "idli", "jalebi")
    tray = Image.new("RGB", (1000, 1000), (200, 205, 208))
    for i, name in enumerate(names):
        tray.paste(Image.open(PHOTOS / f"{name}-1.jpg").convert("RGB").resize((420, 420)), (50 + 480 * (i % 2), 50 + 480 * (i // 2)))
    found, _, unnamed = engine.analyze(tray)
    boxes = [b for f in found for b in f["boxes"]] + [u["box"] for u in unnamed]
    for i in range(4):
        x, y = (260 + 480 * (i % 2)) / 1000, (260 + 480 * (i // 2)) / 1000
        assert any(b[0] < x < b[2] and b[1] < y < b[3] for b in boxes), names[i]


@needs_model
def test_classes_match_nutrition_table(db, engine):
    engine.recognizer.load()
    known = set(db.scalars(select(FoodItem.food_key)))
    assert set(engine.recognizer.classes) - {"not_food"} <= known


@needs_model
def test_probabilities_are_valid(engine):
    r = engine.recognizer.classify([Image.new("RGB", (300, 200), (120, 90, 60))])[0]
    assert 0 <= r["confidence"] <= 1 and r["state"] in ("confident", "uncertain", "unknown", "not_food")


@needs_model
@pytest.mark.parametrize("p", sorted(PHOTOS.glob("*.jpg")), ids=lambda p: p.stem)
def test_real_photos(engine, p):
    """File name: expected-label[+label].jpg, or not_food-*.jpg."""
    want = p.stem.split("-")[0]
    found, _, _ = engine.analyze(Image.open(p).convert("RGB"))
    labels = {f["label"] for f in found if f["state"] != "unknown"}
    assert not labels if want == "not_food" else set(want.split("+")) <= labels


@needs_model
def test_api_full_flow(user):
    p = next(iter(sorted(PHOTOS.glob("pizza*.jpg"))), None)
    if not p:
        pytest.skip("no sample photo")
    r = user.call("POST", "/analyze-food", files={"image": ("meal.jpg", open(p, "rb"))}).json()
    assert r["state"] == "ok" and r["heatmap"].startswith("data:image/png")
    i = r["items"][0]
    assert i["weight_source"] == "assumed" and i["nutrients"]["calories"] > 0
    e = user.call("POST", "/estimate-portion", json={"analysis": r["analysis"], "line": [.1, .5, .9, .5], "length_cm": 27, "items": [{"proof": i["proof"], "food_id": i["food"]["food_id"]}]}).json()
    assert e["items"][0]["low"] < e["items"][0]["weight"] < e["items"][0]["high"]
    rg = user.call("POST", "/analyze-region", json={"analysis": r["analysis"], "box": [.1, .1, .9, .9]}).json()
    assert rg["item"]["food"]["name"]
    payload = {"analysis": r["analysis"], "type": "dinner", "date": date.today().isoformat(), "items": [{"food_id": i["food"]["food_id"], "weight": 200, "weight_source": "manual", "proof": i["proof"]}]}
    m = user.call("POST", "/meals", json=payload)
    assert m.status_code == 201 and m.json()["meal"]["items"][0]["confidence"] == i["confidence"]
    assert user.call("GET", f"/meals/{m.json()['meal']['meal_id']}/image").headers["content-type"] == "image/jpeg"
    assert user.call("POST", "/meals", json=payload).status_code == 409


@needs_model
def test_low_quality_photo_does_not_crash(engine):
    for im in (Image.new("RGB", (64, 64)), Image.effect_noise((400, 300), 80).convert("RGB"), Image.new("RGB", (2000, 80), "white").filter(ImageFilter.BLUR)):
        engine.analyze(im)


def test_upload_rejects_wrong_type(user):
    r = user.call("POST", "/analyze-food", files={"image": ("x.gif", picture("GIF"))})
    assert r.status_code == 422 and "JPG" in r.json()["error"]
    assert user.call("POST", "/analyze-food").status_code == 422


def test_upload_size_limit(app, user):
    app.state.settings.max_upload = 1000
    r = user.call("POST", "/analyze-food", files={"image": ("x.png", picture("PNG", (900, 900)))})
    assert r.status_code == 413
