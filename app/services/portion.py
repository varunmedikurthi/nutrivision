"""Portion size. An ordinary photo has no scale, so weight is never measured here.

1. Default: the usual serving from the nutrition table, labelled "assumed".
2. With a reference: the person marks something of known length (plate, katori, card). That gives cm per pixel,
   the food mask gives an area in cm2, and area x typical grams per cm2 for that food gives a rough weight.
3. The person can always type the weight.
"""
import math
import numpy as np

SPREAD = .4  # food depth is invisible from above; show +/- 40 % around a reference-based weight


def food_area(mask, box):
    """Share of the whole photo covered by food inside the box (fractions 0-1)."""
    h, w = mask.shape
    x = (np.arange(w) + .5) / w
    y = (np.arange(h) + .5) / h
    inside = ((x >= box[0]) & (x <= box[2]))[None] & ((y >= box[1]) & (y <= box[3]))[:, None]
    area = float((mask * inside > .5).mean())
    whole = (box[2] - box[0]) * (box[3] - box[1])
    return area if area > .15 * whole else .6 * whole  # mask missed the food: fall back to a typical fill


def from_reference(area_share, width, height, line, length_cm, grams_per_cm2):
    """line = [x1, y1, x2, y2] as fractions of the photo. Returns (grams, low, high)."""
    px = math.hypot((line[2] - line[0]) * width, (line[3] - line[1]) * height)
    if px < .03 * max(width, height):
        raise ValueError("Draw a longer line, across the whole reference object.")
    cm2 = area_share * width * height * (length_cm / px) ** 2
    grams = min(max(cm2 * grams_per_cm2, 1), 3000)
    return round(grams), round(grams * (1 - SPREAD)), round(grams * (1 + SPREAD))
