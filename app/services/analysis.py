"""The full pipeline for one photo: propose regions, classify each, remove double counts, attach portions."""
import cv2
import numpy as np
from .detector import Detector, iou, nms
from .portion import food_area
from .recognizer import Recognizer

MIN_AREA = .015


class Analyzer:
    def __init__(self, folder):
        self.recognizer, self.detector = Recognizer(folder), Detector(folder)

    @staticmethod
    def crop(im, box, pad=.06):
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

    def analyze(self, im):
        mask = self.recognizer.food_mask(im)
        islands = self.mask_regions(mask)
        boxes = self.detector.propose(im) + islands
        boxes = [b for b in boxes if (b[2] - b[0]) * (b[3] - b[1]) >= MIN_AREA]
        if boxes:
            arr = np.array(boxes)
            boxes = [arr[i] for i in nms(arr, np.linspace(1, .5, len(arr)), .6)][:10]
        results = self.recognizer.classify([im] + [self.crop(im, b) for b in boxes])
        whole, parts = results[0], [dict(r, box=b) for r, b in zip(results[1:], boxes)]
        parts = [p for p in parts if p["state"] in ("confident", "uncertain")]
        parts = self.remove_overlaps(parts)
        labels = {p["label"] for p in parts}
        others = [p["confidence"] for p in parts if p["label"] != whole["label"]]
        one_dish = (len(parts) < 2 or (labels == {whole["label"]} and len(parts) < 2)
                    or (whole["state"] == "confident" and whole["confidence"] >= .8 and max(others, default=0) < .7 and len(labels) > 1))
        if one_dish:
            best = max([whole] + parts, key=lambda r: r["confidence"] if r["state"] != "not_food" else -1)
            if "box" not in best:
                best = dict(best, box=self.outline(islands))
            found = [] if best["state"] == "not_food" else [dict(best, count=1)]
        else:
            found = self.group(parts)
        for f in found:
            f["area"] = sum(food_area(mask, b) for b in f.get("boxes", [f["box"]]))
        return found, whole

    @staticmethod
    def outline(islands):
        if not islands:
            return np.array([0., 0., 1., 1.])
        a = np.array(islands)
        return np.array([a[:, 0].min(), a[:, 1].min(), a[:, 2].max(), a[:, 3].max()])

    @staticmethod
    def remove_overlaps(parts):
        """Keep the most confident of any two regions that mostly cover the same food."""
        keep = []
        for p in sorted(parts, key=lambda r: -r["confidence"]):
            if keep:
                i, inside = iou(p["box"], np.array([k["box"] for k in keep]))
                if (i > .45).any() or (inside > .7).any():
                    continue
            keep.append(p)
        return keep

    @staticmethod
    def group(parts):
        """Several pieces of the same food become one line with a count."""
        out = {}
        for p in parts:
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
