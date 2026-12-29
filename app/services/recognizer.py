"""Food recognition: one Keras model with three outputs (class logits, feature map, food mask)."""
import base64
import io
import json
import os
import threading
import numpy as np
from PIL import Image, ImageOps

SIZE = 224


class ModelUnavailable(RuntimeError):
    pass


def softmax(z):
    e = np.exp(z - z.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)


class Recognizer:
    def __init__(self, folder):
        self.folder, self.lock, self.model = folder, threading.Lock(), None

    def load(self):
        with self.lock:
            if self.model is not None:
                return self
            path = os.path.join(self.folder, "food_model.keras")
            if not os.path.exists(path):
                raise ModelUnavailable("The recognition model is not installed. You can still add foods by hand.")
            os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
            import tensorflow as tf
            model = tf.keras.models.load_model(path, compile=False)
            with open(os.path.join(self.folder, "model_info.json"), encoding="utf-8") as fh:
                self.info = json.load(fh)
            self.classes = self.info["classes"]
            self.not_food = self.classes.index("not_food")
            self.temperature = self.info["temperature"]
            self.western = np.isin(self.classes, self.info.get("western", []))
            self.sure, self.unsure = self.info["confident_at"], self.info["uncertain_at"]
            self.kernel = model.get_layer("logits").get_weights()[0]
            self._run = tf.function(lambda x: model(x, training=False), input_signature=[tf.TensorSpec([None, SIZE, SIZE, 3], tf.float32)])
            self._run(np.zeros((1, SIZE, SIZE, 3), np.float32))
            self.model = model
        return self

    def forward(self, batch):
        self.load()
        with self.lock:
            return [t.numpy() for t in self._run(np.asarray(batch, np.float32))]

    @staticmethod
    def views(im):
        """Three looks at the same picture: centre crop, whole frame, mirrored centre crop."""
        c = ImageOps.fit(im, (SIZE, SIZE), Image.BILINEAR)
        return [np.asarray(c), np.asarray(im.resize((SIZE, SIZE), Image.BILINEAR)), np.asarray(ImageOps.mirror(c))]

    def probabilities(self, ims, looks=3):
        """Calibrated probability of every class for each picture, averaged over the looks, plus the feature maps."""
        batch = [v for im in ims for v in (self.views(im) if looks == 3 else self.views(im)[::2])]
        logits, feats, _ = self.forward(batch)
        return softmax(logits / self.temperature).reshape(len(ims), looks, -1).mean(1), feats[1::looks]

    def describe(self, q, top=5):
        """Ranked foods for one row of probabilities, and how much to trust the first one."""
        order = [i for i in np.argsort(-q) if i != self.not_food][:top]
        conf = float(q[order[0]])
        state = ("not_food" if q.argmax() == self.not_food else
                 "confident" if conf >= self.sure else "uncertain" if conf >= self.unsure else "unknown")
        return {"label": self.classes[order[0]], "confidence": conf, "state": state, "not_food": float(q[self.not_food]),
                "top": [(self.classes[i], float(q[i])) for i in order], "index": int(order[0])}

    def classify(self, ims):
        p, feats = self.probabilities(ims)
        return [dict(self.describe(q), features=f) for q, f in zip(p, feats)]

    def food_mask(self, im):
        """Probability that each cell of a 28 x 28 grid over the whole photo is food."""
        return self.forward([np.asarray(im.resize((SIZE, SIZE), Image.BILINEAR))])[2][0, ..., 0]

    def heatmap(self, result):
        """Class activation map: which regions pushed the score of the predicted food up. Returns a PNG data URL."""
        cam = np.maximum(result["features"] @ self.kernel[:, result["index"]], 0)
        cam = cam / (cam.max() + 1e-6)
        a = np.asarray(Image.fromarray((cam * 255).astype(np.uint8)).resize((112, 112), Image.BICUBIC), np.float32) / 255
        rgba = np.zeros((112, 112, 4), np.uint8)
        rgba[..., 0], rgba[..., 1], rgba[..., 2] = 255, 230 - 150 * a, 40
        rgba[..., 3] = 200 * a ** 1.3
        b = io.BytesIO()
        Image.fromarray(rgba).save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
