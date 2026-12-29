"""The full pipeline for one photo: find regions, name each one, remove double counts, attach portions."""
import cv2
import numpy as np
from .detector import Detector, iou
from .portion import food_area
from .recognizer import Recognizer

MIN_AREA, MAX_AREA = .004, .85   # share of the photo a region may cover
MAX_REGIONS = 36                 # regions named per photo; keeps a full thali to a few seconds on a laptop
SAME = .45                       # overlap from which two regions are looks at the same dish
NOT_FOOD_LIMIT = .5
PLATE = 4                        # this many separate dishes make a plate
CLEAR_WHOLE = .5                 # the photo as a whole already has a clear name
SURE_OTHER = .65                 # another food must be at least this sure to count against one single dish
SURE_PAIR = .45                  # two large dishes side by side need this much each
CLEAR_DISH = .85                 # two different foods this sure always make a plate
NAME_ON_PLATE = .4               # on a plate, a less certain name becomes a suggestion instead
CONTEXT = .15                    # how much a dish from another cuisine still counts on an Indian or Western plate


class Analyzer:
    def __init__(self, folder):
        self.recognizer, self.detector = Recognizer(folder), Detector(folder)

    @staticmethod
    def crop(im, box, pad=.03):
        w, h = box[2] - box[0], box[3] - box[1]
        b = [max(0, box[0] - pad * w), max(0, box[1] - pad * h), min(1, box[2] + pad * w), min(1, box[3] + pad * h)]
        return im.crop((int(b[0] * im.width), int(b[1] * im.height), max(int(b[2] * im.width), int(b[0] * im.width) + 8),
                        max(int(b[3] * im.height), int(b[1] * im.height) + 8)))

    @staticmethod
    def mask_regions(mask):
        """Separate islands of food in the mask; catches dishes YOLOX has no class for."""
        n, _, stats, _ = cv2.connectedComponentsWithStats((mask > .5).astype(np.uint8), connectivity=4)
        g = mask.shape[0]
        return [np.array([x / g, y / g, (x + w) / g, (y + h) / g]) for x, y, w, h, a in stats[1:n] if a >= .03 * g * g]

    def look(self, im):
        """Everything the networks say about the photo. The rules in decide() work on this."""
        mask = self.recognizer.food_mask(im)
        islands = self.mask_regions(mask)
        found = self.detector.propose(im) + [(b, .1) for b in islands]
        area = lambda b: (b[2] - b[0]) * (b[3] - b[1])
        found = sorted((f for f in found if MIN_AREA <= area(f[0]) <= MAX_AREA), key=lambda f: -f[1])[:MAX_REGIONS]
        whole = self.recognizer.classify([im])[0]
        probs = self.recognizer.probabilities([self.crop(im, b) for b, _ in found], looks=2)[0] if found else []
        return mask, islands, [b for b, _ in found], [s for _, s in found], whole, probs

    def decide(self, islands, boxes, scores, whole, probs):
        """Returns (foods with a name, places that look like food but could not be named)."""
        dishes = self.merge(boxes, scores, probs)
        others = [d for d in dishes if d["label"] != whole["label"] and d["confidence"] >= SURE_OTHER]
        need = 4 if whole["confidence"] >= CLEAR_WHOLE else 2
        plate = len(dishes) >= PLATE and len(others) >= need - 1 or len(dishes) >= 2 and len(others) >= need and not self.nested(dishes)
        big = [d for d in dishes if d["confidence"] >= SURE_PAIR and (d["box"][2] - d["box"][0]) * (d["box"][3] - d["box"][1]) >= .15]
        clear = list({d["label"]: d for d in dishes if d["confidence"] >= CLEAR_DISH}.values())
        plate = plate or len(clear) >= 2 and not self.nested(clear)
        if not plate and len(big) == 2 and len({d["label"] for d in big}) == 2 and not self.nested(big):
            plate, dishes = True, big   # two large dishes side by side
        if not plate:
            best = whole
            if whole["state"] not in ("confident", "uncertain") and dishes:
                best = max([whole] + dishes, key=lambda r: r["confidence"] if r["state"] != "not_food" else -1)
            if "box" not in best:
                best = dict(best, box=self.outline(islands))
            return ([] if best["state"] == "not_food" else [dict(best, count=1)]), []
        named = [d for d in dishes if d["confidence"] >= NAME_ON_PLATE]
        return self.group(named), [d for d in dishes if d["confidence"] < NAME_ON_PLATE]

    @staticmethod
    def nested(dishes):
        """True when the regions are mostly parts of one another, as with toppings on one dish."""
        b = np.array([d["box"] for d in dishes])
        return any((iou(x, np.delete(b, i, 0))[1] > .5).any() for i, x in enumerate(b))

    def analyze(self, im):
        mask, islands, boxes, scores, whole, probs = self.look(im)
        found, unnamed = self.decide(islands, boxes, scores, whole, probs)
        for f in found + unnamed:
            f["area"] = sum(food_area(mask, b) for b in f.get("boxes", [f["box"]]))
        return found, whole, unnamed

    def merge(self, boxes, scores, probs):
        """One entry per dish. Overlapping regions vote on the name; a region around several dishes is dropped."""
        if not len(boxes):
            return []
        b, s, p = np.array(boxes), np.array(scores), np.array(probs)
        food = 1 - p[:, self.recognizer.not_food]
        ok = food >= 1 - NOT_FOOD_LIMIT
        b, s, p, food = b[ok], s[ok], p[ok], food[ok]
        area = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
        mid = np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2], 1)
        left, dishes = list(np.argsort(-s * food)), []
        # a plate or tray: several clearly separate, much smaller regions sit inside it
        for i in list(left):
            inside = [j for j in left if area[j] < .4 * area[i] and b[i, 0] < mid[j, 0] < b[i, 2] and b[i, 1] < mid[j, 1] < b[i, 3] and s[j] >= .3 * s[i]]
            apart = []
            for j in inside:
                if not apart or (iou(b[j], b[apart])[1] < .3).all():
                    apart.append(j)
            if len(apart) >= 3 or (len(apart) == 2 and area[apart].sum() > .45 * area[i]):
                left.remove(i)
        while left:
            i = left[0]
            o, inside = iou(b[i], b[left])
            same = o >= SAME
            votes = np.array(left)[same]
            q = np.average(p[votes], axis=0, weights=o[same] * (.3 + s[votes]))
            dishes.append((q, b[i]))
            left = [j for j, a, c in zip(left, o, inside) if a < SAME and c < .6]
        if len(dishes) >= PLATE:
            dishes = self.in_context(dishes)
        dishes = [dict(self.recognizer.describe(q), box=x) for q, x in dishes]
        return [d for d in dishes if d["state"] != "not_food"]

    def in_context(self, dishes):
        """Dishes on one plate usually share a cuisine, so the plate as a whole helps to name each of them."""
        western = self.recognizer.western
        share = np.mean([q[western].sum() / (1 - q[self.recognizer.not_food] + 1e-6) for q, _ in dishes])
        weight = np.ones(len(western))
        weight[western] = CONTEXT + (1 - CONTEXT) * share
        weight[~western] = CONTEXT + (1 - CONTEXT) * (1 - share)
        weight /= weight.max()
        weight[self.recognizer.not_food] = 1
        return [(q * weight / (q * weight).sum(), x) for q, x in dishes]

    @staticmethod
    def outline(islands):
        if not islands:
            return np.array([0., 0., 1., 1.])
        a = np.array(islands)
        return np.array([a[:, 0].min(), a[:, 1].min(), a[:, 2].max(), a[:, 3].max()])

    @staticmethod
    def group(parts):
        """Several pieces of the same food become one line with a count."""
        out = {}
        for p in sorted(parts, key=lambda r: -r["confidence"]):
            if p["label"] in out:
                o = out[p["label"]]
                o["count"] += 1
                o["boxes"].append(p["box"])
            else:
                out[p["label"]] = dict(p, count=1, boxes=[p["box"]])
        return list(out.values())

    def region(self, im, box):
        """Classify one region the person drew."""
        r = self.recognizer.classify([self.crop(im, box, 0)])[0]
        return dict(r, box=np.array(box), count=1, area=food_area(self.recognizer.food_mask(im), box))
