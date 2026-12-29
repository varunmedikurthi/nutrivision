"""These run the real trained model on real photos. No predictions are stubbed."""
import os
from pathlib import Path
import numpy as np
import pytest
from PIL import Image, ImageFilter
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


def test_overlapping_regions_count_once():
    big, inside, apart = [0, 0, .6, .6], [.1, .1, .4, .4], [.7, .7, 1, 1]
    kept = Analyzer.remove_overlaps([{"box": np.array(b), "confidence": c} for b, c in ((big, .9), (inside, .6), (apart, .5))])
    assert [k["confidence"] for k in kept] == [.9, .5]


@needs_model
def test_classes_match_nutrition_table(app, engine):
    engine.recognizer.load()
    known = {f.food_key for f in FoodItem.query}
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
    found, _ = engine.analyze(Image.open(p).convert("RGB"))
    labels = {f["label"] for f in found if f["state"] != "unknown"}
    assert not labels if want == "not_food" else set(want.split("+")) <= labels


@needs_model
def test_api_full_flow(user):
    p = next(iter(sorted(PHOTOS.glob("pizza*.jpg"))), None)
    if not p:
        pytest.skip("no sample photo")
    r = user.call("POST", "/analyze-food", data={"image": (open(p, "rb"), "meal.jpg")}).json
    assert r["state"] == "ok" and r["heatmap"].startswith("data:image/png")
    i = r["items"][0]
    assert i["weight_source"] == "assumed" and i["nutrients"]["calories"] > 0
    e = user.call("POST", "/estimate-portion", json={"analysis": r["analysis"], "line": [.1, .5, .9, .5], "length_cm": 27, "items": [{"proof": i["proof"], "food_id": i["food"]["food_id"]}]}).json
    assert e["items"][0]["low"] < e["items"][0]["weight"] < e["items"][0]["high"]
    rg = user.call("POST", "/analyze-region", json={"analysis": r["analysis"], "box": [.1, .1, .9, .9]}).json
    assert rg["item"]["food"]["name"]
    payload = {"analysis": r["analysis"], "type": "dinner", "items": [{"food_id": i["food"]["food_id"], "weight": 200, "weight_source": "manual", "proof": i["proof"]}]}
    m = user.call("POST", "/meals", json=payload)
    assert m.status_code == 201 and m.json["meal"]["items"][0]["confidence"] == i["confidence"]
    assert user.call("GET", f"/meals/{m.json['meal']['meal_id']}/image").mimetype == "image/jpeg"
    assert user.call("POST", "/meals", json=payload).status_code == 409


@needs_model
def test_low_quality_photo_does_not_crash(engine):
    for im in (Image.new("RGB", (64, 64)), Image.effect_noise((400, 300), 80).convert("RGB"), Image.new("RGB", (2000, 80), "white").filter(ImageFilter.BLUR)):
        engine.analyze(im)


def test_upload_rejects_wrong_type(user):
    r = user.call("POST", "/analyze-food", data={"image": (picture("GIF"), "x.gif")})
    assert r.status_code == 422 and "JPG" in r.json["error"]
    assert user.call("POST", "/analyze-food").status_code == 422


def test_upload_size_limit(app, user):
    app.config["MAX_CONTENT_LENGTH"] = 1000
    r = user.call("POST", "/analyze-food", data={"image": (picture("PNG", (900, 900)), "x.png")})
    assert r.status_code == 413
