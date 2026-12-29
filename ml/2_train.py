"""Step 2 - split without leakage, train the classifier head, then fine-tune the upper half of EfficientNetV2-B0."""
import os, json, time, sys
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np, tensorflow as tf
from classes import CLASSES, NOT_FOOD
C = os.environ.get("CACHE", "../../cache"); OUT = os.environ.get("OUT", "../models"); os.makedirs(OUT, exist_ok=True)
EPOCHS = int(os.environ.get("EPOCHS", 6)); BS = 64; SHAPE = (14, 14, 112); K = tf.keras; n_cls = len(CLASSES)
K.utils.set_random_seed(3)
parts = ["food101", "indian", "nonfood"]
meta, src = [], []
mm = []
for p in parts:
    m = json.load(open(f"{C}/{p}.json")); a = np.memmap(f"{C}/{p}.f16", np.float16, "r", shape=(len(m), *SHAPE))
    mm.append(a); src += [(len(mm) - 1, i) for i in range(len(m))]; meta += m
src = np.array(src); y = np.array([m["y"] for m in meta]); view = np.array([m["view"] for m in meta]); split = np.array([m["split"] for m in meta])
origin = np.array([m["src"] for m in meta]); print("cached views", len(y), flush=True)

def fetch(ids):
    ids = np.asarray(ids); out = np.empty((len(ids), *SHAPE), np.float32); s = src[ids]
    for k in range(3):
        w = np.where(s[:, 0] == k)[0]
        if len(w): o = w[np.argsort(s[w, 1])]; out[o] = mm[k][s[o, 1]]
    return out

base = K.applications.EfficientNetV2B0(include_top=False, input_shape=(224, 224, 3))
upper = K.Model(base.get_layer("block5e_add").output, base.get_layer("top_activation").output, name="upper")
pool = tf.function(lambda x: tf.reduce_mean(upper(x, training=False), (1, 2)), reduce_retracing=True)
pf = f"{C}/pooled.npy"
if os.path.exists(pf): P = np.load(pf)
else:
    t = time.time(); P = np.concatenate([pool(fetch(range(i, min(i + 128, len(y))))).numpy() for i in range(0, len(y), 128)]); np.save(pf, P)
    print("pooled", P.shape, round(time.time() - t), "s", flush=True)

# --- leakage-safe split of the pooled Indian data: near-duplicates always stay on the same side -----------------
ind = np.where((split == "pool") & (view == 0))[0]
U = P / np.linalg.norm(P, axis=1, keepdims=True)
H = np.array([[int(c) for c in meta[i]["h"]] for i in ind], np.int8)
par = list(range(len(ind)))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for c in np.unique(y[ind]):
    j = np.where(y[ind] == c)[0]; S = U[ind[j]] @ U[ind[j]].T; D = (H[j][:, None] != H[j][None]).sum(-1)
    for a, b in zip(*np.where(np.triu((S > .90) | (D <= 5), 1))): par[root(j[a])] = root(j[b])
g = np.array([root(a) for a in range(len(ind))]); print("indian photos", len(ind), "distinct groups", len(np.unique(g)))
rng = np.random.default_rng(5); role = {}
for c in np.unique(y[ind]):
    gs, n = np.unique(g[y[ind] == c], return_counts=True); o = rng.permutation(len(gs)); tot = n.sum(); cum = 0
    for q in o:
        role[(c, gs[q])] = "test" if cum < .15 * tot and n[q] < .1 * tot + 2 else "val" if cum < .25 * tot and n[q] < .1 * tot + 2 else "train"; cum += n[q]
gmap = {(meta[i]["src"], meta[i]["g"]): role[(y[i], g[k])] for k, i in enumerate(ind)}
split = np.array([gmap[(m["src"], m["g"])] if s == "pool" else s for m, s in zip(meta, split)])
# an Indian-set photo that also exists in the Food-101 test set must not be trained on
ft = np.where((origin == "food101") & (split == "test"))[0]; it = np.where(np.isin(origin, ["sohl", "snow"]) & (split != "test"))[0]; drop = []
for c in np.unique(y[it]):
    a, b = it[y[it] == c], ft[y[ft] == c]
    if len(b): drop += list(a[(U[a] @ U[b].T).max(1) > .93])
split[drop] = "dropped"; print("dropped as copies of Food-101 test photos:", len(drop))
tr = np.where(split == "train")[0]; va = np.where((split == "val") & (view == 0))[0]; te = np.where((split == "test") & (view == 0))[0]
print("train views", len(tr), "val", len(va), "test", len(te), flush=True)
cnt = np.bincount(y[tr], minlength=n_cls); print("fewest train views:", sorted((int(v), CLASSES[i]) for i, v in enumerate(cnt))[:8])
np.savez(f"{C}/split.npz", tr=tr, va=va, te=te, y=y, origin=origin)

# --- stage 1: classifier on frozen features ---------------------------------------------------------------------
w = (cnt.mean() / np.maximum(cnt, 1)) ** .5; w = np.clip(w / w.mean(), .4, 3)
head = K.Sequential([K.Input((1280,)), K.layers.Dropout(.3), K.layers.Dense(n_cls, name="logits", kernel_regularizer=K.regularizers.l2(2e-5))])
loss = K.losses.CategoricalCrossentropy(from_logits=True, label_smoothing=.1); Y = np.eye(n_cls, dtype="f")
head.compile(K.optimizers.Adam(2e-3), loss, metrics=["accuracy"])
h1 = head.fit(P[tr], Y[y[tr]], 256, 14, 2, validation_data=(P[va], Y[y[va]]), class_weight=dict(enumerate(w)),
              callbacks=[K.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=.4, patience=2)])
s1 = float((head.predict(P[te], 512, 0).argmax(1) == y[te]).mean()); print("stage 1 test accuracy", s1, flush=True)

if EPOCHS == 0:  # quick run: keep the ImageNet network as it is, use the new classifier only
    np.save(f"{C}/val_logits.npy", head.predict(P[va], 512, 0)); np.save(f"{C}/test_logits.npy", head.predict(P[te], 512, 0))
    json.dump(dict(stage1={k: [float(a) for a in v] for k, v in h1.history.items()}, stage2=[], stage1_test=s1, stage2_test=s1, indian_photos=len(ind),
                   indian_groups=int(len(np.unique(g))), dropped=len(drop), train_views=len(tr), val=len(va), test=len(te)), open(f"{C}/history.json", "w"))
    upper.save_weights(f"{C}/upper.weights.h5"); np.savez(f"{C}/head.npz", *head.get_layer("logits").get_weights()); sys.exit()

# --- stage 2: fine-tune upper blocks + head ---------------------------------------------------------------------
inp = K.Input(SHAPE); f = upper(inp, training=False); logits = head(K.layers.GlobalAveragePooling2D()(f)); net = K.Model(inp, logits)
upper.trainable = True
steps = len(tr) // BS * EPOCHS
lr = K.optimizers.schedules.CosineDecay(2e-5, steps, alpha=.02, warmup_target=3e-4, warmup_steps=400)
opt = K.optimizers.AdamW(lr, weight_decay=2e-2, clipnorm=1.0)
ema = [tf.Variable(v, trainable=False) for v in net.trainable_variables]; W = tf.constant(w, tf.float32)
@tf.function(reduce_retracing=True)
def step(x, yy, lam):
    x2, y2 = tf.reverse(x, [0]), tf.reverse(yy, [0]); fl = tf.random.uniform(()) < .5
    x = tf.cond(fl, lambda: tf.reverse(x, [2]), lambda: x); x = lam * x + (1 - lam) * x2
    t = lam * tf.one_hot(yy, n_cls) + (1 - lam) * tf.one_hot(y2, n_cls); t = .92 * t + .08 / n_cls
    sw = lam * tf.gather(W, yy) + (1 - lam) * tf.gather(W, y2)
    with tf.GradientTape() as tape:
        z = net(x, training=True); l = tf.reduce_mean(sw * tf.nn.softmax_cross_entropy_with_logits(t, z))
    gr = tape.gradient(l, net.trainable_variables); opt.apply_gradients(zip(gr, net.trainable_variables))
    for e, v in zip(ema, net.trainable_variables): e.assign(.998 * e + .002 * v)
    return l, tf.reduce_mean(tf.cast(tf.argmax(z, 1, tf.int32) == yy, tf.float32))
infer = tf.function(lambda x: net(x, training=False), reduce_retracing=True)
def run(ids): return np.concatenate([infer(fetch(ids[i:i + 128])).numpy() for i in range(0, len(ids), 128)])
hist = dict(stage1={k: [float(a) for a in v] for k, v in h1.history.items()}, stage2=[]); t0 = time.time()
for ep in range(EPOCHS):
    o = rng.permutation(tr); L = []; A = []
    for i in range(len(tr) // BS):
        b = o[i * BS:(i + 1) * BS]; lam = float(rng.beta(.2, .2)) if rng.random() < .5 else 1.0
        l, a = step(tf.constant(fetch(b)), tf.constant(y[b], tf.int32), tf.constant(max(lam, 1 - lam), tf.float32)); L.append(float(l)); A.append(float(a))
        if i % 200 == 0: print(f"ep {ep} {i}/{len(tr)//BS} loss {np.mean(L[-200:]):.3f} acc {np.mean(A[-200:]):.3f} {time.time()-t0:.0f}s", flush=True)
    raw = [v.numpy() for v in net.trainable_variables]
    [v.assign(e) for v, e in zip(net.trainable_variables, ema)]
    z = run(va); acc = float((z.argmax(1) == y[va]).mean()); hist["stage2"].append(dict(loss=float(np.mean(L)), acc=float(np.mean(A)), val_acc=acc))
    print("epoch", ep, "val accuracy", acc, flush=True); net.save_weights(f"{C}/net.weights.h5")
    if ep < EPOCHS - 1: [v.assign(r) for v, r in zip(net.trainable_variables, raw)]
np.save(f"{C}/val_logits.npy", run(va)); np.save(f"{C}/test_logits.npy", run(te))
hist.update(stage1_test=s1, stage2_test=float((np.load(f"{C}/test_logits.npy").argmax(1) == y[te]).mean()), indian_photos=len(ind), indian_groups=int(len(np.unique(g))), dropped=len(drop), train_views=len(tr), val=len(va), test=len(te))
json.dump(hist, open(f"{C}/history.json", "w")); print("test accuracy", hist["stage2_test"])
upper.save_weights(f"{C}/upper.weights.h5"); np.savez(f"{C}/head.npz", *head.get_layer("logits").get_weights())
