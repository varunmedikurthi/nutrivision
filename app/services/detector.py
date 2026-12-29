"""Finds where separate foods are, using YOLOX-S (Apache-2.0, trained on COCO) through ONNX Runtime.

YOLOX proposes regions only. The food name always comes from our own classifier.
"""
import os
import threading
import numpy as np
from PIL import Image

SIDE = 640
# COCO ids: wine glass, cup, bowl, then banana ... cake
FOOD_IDS = np.array([40, 41, 45, *range(46, 56)])


def iou(a, b):
    w = np.maximum(0, np.minimum(a[2], b[:, 2]) - np.maximum(a[0], b[:, 0]))
    h = np.maximum(0, np.minimum(a[3], b[:, 3]) - np.maximum(a[1], b[:, 1]))
    inter, area = w * h, lambda x: (x[..., 2] - x[..., 0]) * (x[..., 3] - x[..., 1])
    return inter / (area(a) + area(b) - inter + 1e-9), inter / (np.minimum(area(a), area(b)) + 1e-9)


def nms(boxes, scores, thr=.5):
    order, keep = np.argsort(-scores), []
    while len(order):
        i, order = order[0], order[1:]
        keep.append(i)
        if len(order):
            order = order[iou(boxes[i], boxes[order])[0] < thr]
    return keep


class Detector:
    def __init__(self, folder):
        self.path, self.lock, self.session = os.path.join(folder, "yolox_s.onnx"), threading.Lock(), None

    def load(self):
        with self.lock:
            if self.session is None and os.path.exists(self.path):
                import onnxruntime as ort
                self.session = ort.InferenceSession(self.path, providers=["CPUExecutionProvider"])
                g = [np.stack(np.meshgrid(np.arange(SIDE // s), np.arange(SIDE // s)), -1).reshape(-1, 2) for s in (8, 16, 32)]
                self.grid = np.concatenate(g).astype(np.float32)
                self.stride = np.concatenate([np.full((len(x), 1), s, np.float32) for x, s in zip(g, (8, 16, 32))])
        return self.session

    def propose(self, im, min_score=.02, limit=60):
        """(box, score) pairs, strongest first. Boxes are fractions of the photo: [x1, y1, x2, y2]."""
        if not self.load():
            return []
        r = min(SIDE / im.width, SIDE / im.height)
        small = np.asarray(im.resize((round(im.width * r), round(im.height * r)), Image.BILINEAR))[:, :, ::-1]
        x = np.full((SIDE, SIDE, 3), 114, np.float32)
        x[:small.shape[0], :small.shape[1]] = small
        o = self.session.run(None, {self.session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0]
        xy, wh = (o[:, :2] + self.grid) * self.stride, np.exp(o[:, 2:4]) * self.stride
        score = (o[:, 4:5] * o[:, 5:][:, FOOD_IDS]).max(1)
        keep = score >= min_score
        boxes, score = np.concatenate([xy - wh / 2, xy + wh / 2], 1)[keep] / r, score[keep]
        boxes = (boxes / ([im.width, im.height] * 2)).clip(0, 1)
        return [(boxes[i], float(score[i])) for i in nms(boxes, score, .75)][:limit]
