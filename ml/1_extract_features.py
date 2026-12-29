"""Step 1 - read every dataset, run the frozen lower half of EfficientNetV2-B0 once, cache the result.

Everything up to `block5e_add` is frozen during training, so its output never changes. Caching it means the
upper half can be fine-tuned for many epochs on an ordinary CPU.
"""
import os, io, sys, json, glob, tarfile, zipfile, random, queue, threading
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageFile
from classes import *
ImageFile.LOAD_TRUNCATED_IMAGES = True
DATA, OUT = os.environ.get("DATA", "../../data"), os.environ.get("CACHE", "../../cache")
os.makedirs(OUT, exist_ok=True)
IDX = {c: i for i, c in enumerate(CLASSES)}
TRAIN_PER_CLASS, VAL_PER_CLASS = int(os.environ.get("TRAIN_PER_CLASS", 400)), 20
SIZE = 224

def open_rgb(b, draft=300):
    im = Image.open(io.BytesIO(b)); im.draft("RGB", (draft, draft))
    return ImageOps.exif_transpose(im).convert("RGB")

def center(im):
    return ImageOps.fit(im, (SIZE, SIZE), Image.BILINEAR, bleed=0.03)

def augment(im, rng):
    w, h = im.size
    s = rng.uniform(.4, 1) ** .5; r = rng.uniform(.8, 1.25)
    cw, ch = min(w, int(min(w, h) * s * r) or 1), min(h, int(min(w, h) * s / r) or 1)
    if rng.random() < .35: cw, ch = int(w * rng.uniform(.8, 1)), int(h * rng.uniform(.8, 1))
    x, y = rng.randint(0, w - cw), rng.randint(0, h - ch)
    im = im.crop((x, y, x + cw, y + ch))
    if rng.random() < .5: im = ImageOps.mirror(im)
    im = im.rotate(rng.uniform(-12, 12), Image.BILINEAR, fillcolor=None) if rng.random() < .3 else im
    im = im.resize((SIZE, SIZE), Image.BILINEAR)
    for E_ in (ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color):
        im = E_(im).enhance(rng.uniform(.75, 1.25))
    return im

def dhash(im):
    a = np.asarray(im.convert("L").resize((9, 8), Image.BILINEAR), int)
    return "".join("1" if v else "0" for v in (a[:, 1:] > a[:, :-1]).ravel())

def food101():
    """Official split: train.txt / test.txt are inside the archive (meta/), so read them first."""
    meta = json.load(open(f"{DATA}/food101_meta.json"))
    rng = random.Random(0); role = {}
    for c in FOOD101:
        tr = meta["train"][c][:]; rng.shuffle(tr)
        for n in tr[:VAL_PER_CLASS]: role[n] = "val"
        for n in tr[VAL_PER_CLASS:VAL_PER_CLASS + TRAIN_PER_CLASS]: role[n] = "train"
        for n in meta["test"][c]: role[n] = "test"
    with tarfile.open(f"{DATA}/food-101.tar.gz", "r|gz") as t:
        for m in t:
            if m.name.endswith(".jpg"):
                n = m.name.split("images/")[1][:-4]
                if n in role: yield "food101", role[n], n.split("/")[0], t.extractfile(m).read()

def indian():
    import pyarrow.parquet as pq
    for f in sorted(glob.glob(f"{DATA}/hf/sohl-*.parquet")):
        for b in pq.ParquetFile(f).iter_batches(64):
            for r in b.to_pylist(): yield "sohl", "pool", SOHL[r["label"]], r["image"]["bytes"]
    for k, v in SNOW.items():
        for f in sorted(glob.glob(f"{DATA}/snow/{k}/*")): yield "snow", "pool", v, open(f, "rb").read()

def nonfood():
    ann = json.loads(zipfile.ZipFile(f"{DATA}/cocoann.zip").read("annotations/instances_val2017.json"))
    bad = {c["id"] for c in ann["categories"] if c["supercategory"] in ("food", "kitchen") or c["name"] == "dining table"}
    foody = {a["image_id"] for a in ann["annotations"] if a["category_id"] in bad}
    z = zipfile.ZipFile(f"{DATA}/coco.zip"); rng = random.Random(1)
    ims = sorted(i["file_name"] for i in ann["images"] if i["id"] not in foody); rng.shuffle(ims)
    for k, n in enumerate(ims):
        yield "coco", "test" if k < 400 else "val" if k < 500 else "train", NOT_FOOD, z.read("val2017/" + n)

def views(src, split, cls, b, rng):
    im = open_rgb(b); c = center(im); h = dhash(im)
    yield c, dict(src=src, split=split, y=IDX[cls], view=0, h=h)
    if src != "food101" and split != "test":
        for v in range(1, 2 if src != "snow" else 4):
            yield augment(im, rng), dict(src=src, split=split, y=IDX[cls], view=v, h=h)

def main(part):
    import tensorflow as tf
    base = tf.keras.applications.EfficientNetV2B0(include_top=False, input_shape=(SIZE, SIZE, 3))
    low = tf.keras.Model(base.input, base.get_layer("block5e_add").output)
    fn = tf.function(lambda x: tf.cast(low(x, training=False), tf.float16), input_signature=[tf.TensorSpec([None, SIZE, SIZE, 3])])
    q = queue.Queue(8); rng = random.Random(7)
    def produce():
        xs, ms = [], []; bad = 0; gid = 0
        for item in {"food101": food101, "indian": indian, "nonfood": nonfood}[part]():
            try:
                for im, m in views(*item, rng): xs.append(np.asarray(im, np.uint8)); m["g"] = gid; ms.append(m)
                gid += 1
            except Exception: bad += 1
            while len(xs) >= 64: q.put((np.stack(xs[:64]), ms[:64])); xs, ms = xs[64:], ms[64:]
        if xs: q.put((np.stack(xs), ms))
        print(part, "unreadable images skipped:", bad, flush=True); q.put(None)
    threading.Thread(target=produce, daemon=True).start()
    meta, n = [], 0
    with open(f"{OUT}/{part}.f16", "wb") as f:
        while (it := q.get()) is not None:
            f.write(fn(it[0].astype("float32")).numpy().tobytes()); meta += it[1]; n += len(it[1])
            if n % 6400 < 64: print(part, n, flush=True)
    json.dump(meta, open(f"{OUT}/{part}.json", "w")); print(part, "done", n, flush=True)

if __name__ == "__main__":
    for p in sys.argv[1:] or ["indian", "nonfood", "food101"]: main(p)
