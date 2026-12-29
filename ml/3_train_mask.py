"""Step 3 - a small food / background mask head on the same frozen features, trained on FoodSeg103 (Apache-2.0)."""
import os, io, json, glob
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np, tensorflow as tf, pyarrow.parquet as pq
from PIL import Image
DATA, C = os.environ.get("DATA", "../../data"), os.environ.get("CACHE", "../../cache"); MASK_EPOCHS, MASK_PHOTOS = int(os.environ.get("MASK_EPOCHS", 8)), int(os.environ.get("MASK_PHOTOS", 10**6)); K = tf.keras; K.utils.set_random_seed(1)
base = K.applications.EfficientNetV2B0(include_top=False, input_shape=(224, 224, 3))
low = K.Model(base.input, base.get_layer("block5e_add").output); fn = tf.function(lambda x: low(x, training=False), reduce_retracing=True)

def load(part, flip=False):
    X, Y, bx, n = [], [], [], 0
    for f in sorted(glob.glob(f"{DATA}/hf/seg-{part}*.parquet")):
        for b in pq.ParquetFile(f).iter_batches(32, columns=["image", "label"]):
            if n >= MASK_PHOTOS: break
            for r in b.to_pylist():
                im = Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB").resize((224, 224), Image.BILINEAR)
                m = Image.open(io.BytesIO(r["label"]["bytes"])); m = Image.fromarray(((np.asarray(m) > 0) * 255).astype(np.uint8)).resize((224, 224), Image.BILINEAR)
                a, t = np.asarray(im), np.asarray(m.resize((28, 28), Image.BOX), np.float32) / 255
                if flip and n % 2: a, t = a[:, ::-1], t[:, ::-1]
                bx.append(a); Y.append(t); n += 1
            X.append(fn(np.stack(bx).astype("f")).numpy().astype(np.float16)); bx = []
    return np.concatenate(X), np.stack(Y)[..., None]
Xt, Yt = load("train", True); Xv, Yv = load("validation"); print(Xt.shape, Xv.shape, flush=True)
meta = json.load(open(f"{C}/nonfood.json")); nf = np.memmap(f"{C}/nonfood.f16", np.float16, "r", shape=(len(meta), 14, 14, 112))
pick = [i for i, m in enumerate(meta) if m["split"] == "train" and m["view"] == 0][:len(Xt) // 7]
Xt = np.concatenate([Xt, nf[pick]]); Yt = np.concatenate([Yt, np.zeros((len(pick), 28, 28, 1), "f")])
i = K.Input((14, 14, 112)); x = K.layers.Conv2D(96, 3, padding="same", activation="relu")(K.layers.SpatialDropout2D(.1)(i))
x = K.layers.Conv2D(64, 3, padding="same", dilation_rate=3, activation="relu")(x); x = K.layers.UpSampling2D(2, interpolation="bilinear")(x)
x = K.layers.Conv2D(32, 3, padding="same", activation="relu")(x); m = K.Model(i, K.layers.Conv2D(1, 1, activation="sigmoid")(x), name="mask_head")
m.compile(K.optimizers.Adam(K.optimizers.schedules.CosineDecay(1e-3, MASK_EPOCHS * len(Xt) // 32)), "binary_crossentropy")
m.fit(Xt.astype("f"), Yt, 32, MASK_EPOCHS, 2, validation_data=(Xv.astype("f"), Yv))
p, t = m.predict(Xv.astype("f"), 64, 0) > .5, Yv > .5
iou = float((p & t).sum() / (p | t).sum()); acc = float((p == t).mean()); print("food IoU", iou, "pixel accuracy", acc)
json.dump(dict(food_iou=iou, pixel_accuracy=acc, images=len(Xv)), open(f"{C}/mask_metrics.json", "w")); m.save_weights(f"{C}/mask.weights.h5")
