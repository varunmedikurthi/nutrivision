"""Step 3b - extra training pictures for full plates.

Single-dish photos look different from a small steel bowl on a thali. This step takes TRAINING photos only, places them in
bowls, on plates and next to each other, crops them the way the website crops a region, and caches the features.
"""
import os, io, json, random, sys, zipfile, importlib, threading, queue
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance
from classes import CLASSES, NOT_FOOD, FOOD101
ex = importlib.import_module("1_extract_features")
C = ex.OUT; IDX = ex.IDX; rng = random.Random(11); S = 256
PER_INDIAN, PER_WESTERN, NEGATIVE = int(os.environ.get("PER_INDIAN", 190)), int(os.environ.get("PER_WESTERN", 40)), int(os.environ.get("NEGATIVE", 3500))


def training_ids():
    z = np.load(f"{C}/split.npz"); tr = set(z["tr"].tolist()); out = {}; off = 0
    for part in ("food101", "indian", "nonfood"):
        m = json.load(open(f"{C}/{part}.json")); out[part] = {}
        for i, r in enumerate(m):
            if r["view"] == 0 and off + i in tr: out[part][r["g"]] = r["y"]
        off += len(m)
    return out


def metal():
    a, b = rng.uniform(70, 215), rng.uniform(70, 235); tint = np.array(rng.choice([(1, 1, 1), (1, 1, 1), (.98, 1, 1.03), (1.05, .93, .62), (1, .98, .95)]))
    t = rng.uniform(0, 6.28); g = np.linspace(-1, 1, S); x, y = np.meshgrid(g, g); w = (x * np.cos(t) + y * np.sin(t)) * .5 + .5
    im = (a + (b - a) * w + 14 * np.sin(w * rng.uniform(4, 30)))[..., None] * tint + np.random.normal(0, 3, (S, S, 1))
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))


def ground(scenes):
    k = rng.random()
    if k < .6: return metal()
    if k < .85 and scenes: return ImageOps.fit(rng.choice(scenes), (S, S))
    return Image.new("RGB", (S, S), tuple(rng.choice([rng.randint(0, 255)] * 1 + [255, 240, 30]) for _ in range(3)))


def piece(im):
    """A close-up of the food itself."""
    w, h = im.size; s = int(min(w, h) * rng.uniform(.5, .95)); x = int((w - s) * rng.uniform(.3, .7)); y = int((h - s) * rng.uniform(.3, .7))
    im = im.crop((x, y, x + s, y + s)).resize((S, S), Image.BILINEAR)
    return im.rotate(rng.choice([0, 90, 180, 270])) if rng.random() < .5 else im


def put(canvas, food, cx, cy, rx, ry, bowl):
    d = ImageDraw.Draw(canvas)
    if bowl:
        rim = rng.uniform(.05, .16); shade = rng.randint(120, 245)
        off = ry * rng.uniform(0, .25)
        d.ellipse((cx - rx, cy - ry + off, cx + rx, cy + ry + off), fill=(int(shade * .55),) * 3)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(shade, shade, int(shade * rng.uniform(.8, 1))))
        rx, ry = rx * (1 - rim), ry * (1 - rim)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(int(shade * .5),) * 3); rx, ry = rx * .96, ry * .96
    f = food.resize((max(8, int(2 * rx)), max(8, int(2 * ry))), Image.BILINEAR); m = Image.new("L", f.size, 0); q = ImageDraw.Draw(m)
    if bowl or rng.random() < .4: q.ellipse((0, 0, f.width - 1, f.height - 1), fill=255)
    else:
        n = 14; t = np.linspace(0, 6.283, n, endpoint=False); r = np.array([rng.uniform(.78, 1) for _ in t])
        q.polygon([(f.width / 2 * (1 + a * np.cos(b)), f.height / 2 * (1 + a * np.sin(b))) for a, b in zip(r, t)], fill=255); m = m.filter(ImageFilter.GaussianBlur(3))
    canvas.paste(f, (int(cx - rx), int(cy - ry)), m)


def finish(im):
    small = rng.choice([40, 60, 90, 130, 256]) if rng.random() < .55 else 256
    if small < 256: im = im.resize((small, small), Image.BILINEAR)
    im = im.resize((ex.SIZE, ex.SIZE), Image.BILINEAR)
    for E_ in (ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color): im = E_(im).enhance(rng.uniform(.7, 1.35))
    return ImageOps.mirror(im) if rng.random() < .5 else im


def positive(im, pool, scenes):
    c = ground(scenes); bowl = rng.random() < .65; r = S * rng.uniform(.36, .54); asp = rng.uniform(.62, 1) if rng.random() < .5 else 1
    cx, cy = S / 2 + rng.uniform(-22, 22), S / 2 + rng.uniform(-22, 22)
    for _ in range(rng.randint(0, 4)):  # neighbours peeking in from the sides
        t = rng.uniform(0, 6.283); d = r * 2.05; put(c, piece(rng.choice(pool)), cx + d * np.cos(t), cy + d * asp * np.sin(t), r, r * asp, rng.random() < .7)
    put(c, piece(im), cx, cy, r, r * asp, bowl)
    return finish(c)


def negative(pool, scenes):
    """Empty metal, plate edges, gaps between bowls: a region here must be ignored."""
    c = ground(scenes); d = ImageDraw.Draw(c)
    if rng.random() < .5:
        r = S * rng.uniform(.5, 2); x, y = rng.uniform(-r, S + r), rng.uniform(-r, S + r)
        for k in range(3): d.ellipse((x - r + 6 * k, y - r + 6 * k, x + r - 6 * k, y + r - 6 * k), outline=(rng.randint(60, 250),) * 3, width=4)
    if rng.random() < .35:  # an empty bowl or a glass
        r = S * rng.uniform(.3, .5); v = rng.randint(90, 240)
        for k in range(4): d.ellipse((S / 2 - r + k * 9, S / 2 - r + k * 9, S / 2 + r - k * 9, S / 2 + r - k * 9), fill=(max(0, v - k * rng.randint(0, 40)),) * 3)
    r = S * rng.uniform(.35, .6)
    for _ in range(rng.randint(1, 4)):
        t = rng.uniform(0, 6.283); q = S * .5 + r * rng.uniform(.72, 1); put(c, piece(rng.choice(pool)), S / 2 + q * np.cos(t), S / 2 + q * np.sin(t), r, r, rng.random() < .7)
    return finish(c)


def main():
    import tensorflow as tf
    ids = training_ids(); K = tf.keras; by = {}
    scenes = []
    for k, (_, _, _, b) in enumerate(ex.nonfood()):
        if k in ids["nonfood"] and len(scenes) < 500: scenes.append(ex.open_rgb(b).resize((S, S)))
        if len(scenes) == 500: break
    want = {}
    for part, n in (("indian", PER_INDIAN), ("food101", PER_WESTERN)):
        g = {}
        for i, yy in ids[part].items(): g.setdefault(yy, []).append(i)
        for yy, v in g.items(): rng.shuffle(v); want.update({(part, i): max(1, round(n / min(len(v), n))) for i in v[:n]})
    base = K.applications.EfficientNetV2B0(include_top=False, input_shape=(224, 224, 3), pooling="avg")
    fn = tf.function(lambda x: base(x, training=False), input_signature=[tf.TensorSpec([None, 224, 224, 3])]); q = queue.Queue(8)

    def produce():
        xs, ys, pool = [], [], []; made = 0
        for part, gen in (("indian", ex.indian), ("food101", ex.food101)):
            for gid, (_, _, _, b) in enumerate(stream(gen, part)):
                k = want.get((part, gid))
                if not k: continue
                try: im = ex.open_rgb(b)
                except Exception: continue
                if len(pool) < 600: pool.append(im.resize((200, 200)))
                else: pool[rng.randrange(600)] = im.resize((200, 200))
                for _ in range(min(k, 6)): xs.append(np.asarray(positive(im, pool, scenes))); ys.append(ids[part][gid])
                if made < NEGATIVE and rng.random() < .3: xs.append(np.asarray(negative(pool, scenes))); ys.append(IDX[NOT_FOOD]); made += 1
                while len(xs) >= 64: q.put((np.stack(xs[:64]), ys[:64])); xs, ys = xs[64:], ys[64:]
        q.put((np.stack(xs), ys)); q.put(None)

    def stream(gen, part):
        """Same numbering as step 1, where a photo that could not be read did not use up a number."""
        for r in gen():
            try: ex.open_rgb(r[3])
            except Exception: continue
            yield r
    threading.Thread(target=produce, daemon=True).start(); P, Y = [], []
    while (it := q.get()) is not None:
        P.append(fn(it[0].astype("f")).numpy()); Y += it[1]
        if len(P) % 50 == 0: print(len(Y), flush=True)
        if len(P) == 20: Image.fromarray(np.concatenate([np.concatenate(it[0][a:a + 10], 1) for a in range(0, 40, 10)])).save(f"{C}/plate_sample.jpg")
    np.savez(f"{C}/plate.npz", P=np.concatenate(P), y=np.array(Y)); print("plate views", len(Y))

if __name__ == "__main__": main()
