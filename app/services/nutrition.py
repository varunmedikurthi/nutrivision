"""Nutrition arithmetic: value = weight x value per 100 g / 100."""
NUTRIENTS = ("calories", "protein", "carbohydrates", "fat", "fibre")


def nutrients_for(food, grams):
    return {n: round(grams * getattr(food, f"{n}_per_100g") / 100, 1) for n in NUTRIENTS}


def total(parts):
    parts = list(parts)
    return {n: round(sum(p[n] for p in parts), 1) for n in NUTRIENTS}


def food_json(f):
    return {"food_id": f.food_id, "key": f.food_key, "name": f.food_name, "group": f.food_group, "diet": f.diet,
            "per_100g": {n: getattr(f, f"{n}_per_100g") for n in NUTRIENTS},
            "serving": {"label": f.serving_label, "grams": f.serving_grams}, "source": f.source, "source_ref": f.source_ref}


def item_json(i):
    corrected = i.predicted_food_id is not None and i.predicted_food_id != i.food_id
    return {"meal_item_id": i.meal_item_id, "food": food_json(i.food), "weight": i.estimated_weight,
            "weight_source": i.weight_source, "confidence": i.confidence_score,
            "corrected_from": i.predicted_food.food_name if corrected else None,
            "nutrients": nutrients_for(i.food, i.estimated_weight)}


def meal_json(m):
    items = [item_json(i) for i in m.items]
    return {"meal_id": m.meal_id, "date": m.meal_date.isoformat(), "type": m.meal_type, "items": items,
            "image": f"/api/meals/{m.meal_id}/image" if m.image_path else None, "totals": total(i["nutrients"] for i in items)}
