"""Step 4 - calibrate, assemble one .keras file, and write the evaluation report data and figures."""
import os, io, json, csv, sys
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np, tensorflow as tf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from classes import CLASSES, FOOD101, NOT_FOOD
C, OUT, REP = os.environ.get("CACHE", "../../cache"), os.environ.get("OUT", "../models"), "../docs/evaluation"; os.makedirs(REP, exist_ok=True)
K = tf.keras; n = len(CLASSES); S = np.load(f"{C}/split.npz"); y, origin = S["y"], S["origin"]; yv, yt, ot = y[S["va"]], y[S["te"]], origin[S["te"]]
zv, zt = np.load(f"{C}/val_logits.npy"), np.load(f"{C}/test_logits.npy")
sm = lambda z: np.exp(z - z.max(1, keepdims=True)) / np.exp(z - z.max(1, keepdims=True)).sum(1, keepdims=True)
nll = lambda T: -np.log(sm(zv / T)[np.arange(len(yv)), yv] + 1e-9).mean()
T = float(min(np.arange(.3, 2.5, .02), key=nll)); pv, pt = sm(zv / T), sm(zt / T)
def ece(p, t):
    c, ok = p.max(1), p.argmax(1) == t; b = np.minimum((c * 10).astype(int), 9)
    return float(sum((b == k).mean() * abs(c[b == k].mean() - ok[b == k].mean()) for k in range(10) if (b == k).any()))
c, ok = pv.max(1), pv.argmax(1) == yv
sure = next((round(float(t), 2) for t in np.arange(.4, .95, .01) if ok[c >= t].mean() >= .92), .9)
unsure = next((round(float(t), 2) for t in np.arange(.1, .5, .01) if ok[(c >= t) & (c < t + .1)].mean() >= .4), .3)
pred, conf = pt.argmax(1), pt.max(1); top5 = np.argsort(-pt, 1)[:, :5]; hit5 = (top5 == yt[:, None]).any(1)
P, R, F, Sx = precision_recall_fscore_support(yt, pred, labels=range(n), zero_division=0); has = Sx > 0
f101 = np.isin(yt, [CLASSES.index(k) for k in FOOD101]) & (ot == "food101"); ind = np.isin(ot, ["sohl", "snow"]); nf = yt == n - 1
h0 = json.load(open(f"{C}/history.json"))
g = lambda m: dict(images=int(m.sum()), accuracy=float((pred[m] == yt[m]).mean()), top5_accuracy=float(hit5[m].mean()))
mt = dict(model="EfficientNetV2-B0, ImageNet weights, " + ("upper blocks fine-tuned" if h0["stage2"] else "new classifier trained"), classes=n, test_images=len(yt), accuracy=float((pred == yt).mean()), top5_accuracy=float(hit5.mean()),
  precision_macro=float(P[has].mean()), recall_macro=float(R[has].mean()), f1_macro=float(F[has].mean()), f1_weighted=float((F * Sx).sum() / Sx.sum()),
  groups=dict(food101=g(f101), indian=g(ind), not_food=g(nf)), temperature=T, calibration_error_before=ece(sm(zt), yt), calibration_error_after=ece(pt, yt),
  confident_at=sure, uncertain_at=unsure, confident_share=float((conf >= sure).mean()), accuracy_when_confident=float((pred == yt)[conf >= sure].mean()), accuracy_when_not=float((pred == yt)[conf < sure].mean()),
  food_called_not_food=float((pred[~nf] == n - 1).mean()), history=json.load(open(f"{C}/history.json")), mask=json.load(open(f"{C}/mask_metrics.json")))
cm = confusion_matrix(yt, pred, labels=range(n)); off = cm.copy(); np.fill_diagonal(off, 0)
mt["top_confusions"] = [dict(true=CLASSES[a], predicted=CLASSES[b], count=int(off[a, b]), of=int(Sx[a])) for a, b in zip(*np.unravel_index(np.argsort(-off, None)[:20], off.shape))]
json.dump(mt, open(f"{OUT}/metrics.json", "w"), indent=1)
json.dump(dict(classes=CLASSES, temperature=T, confident_at=sure, uncertain_at=unsure, input=[224, 224, 3], preprocessing="RGB 0-255; scaling is inside the network"), open(f"{OUT}/model_info.json", "w"), indent=1)
with open(f"{REP}/per_class.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["class", "test_images", "precision", "recall", "f1"]); [w.writerow([CLASSES[i], int(Sx[i]), *[round(float(v), 4) for v in (P[i], R[i], F[i])]]) for i in range(n) if has[i]]
with open(f"{REP}/confusion_matrix.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["true \\ predicted", *CLASSES]); [w.writerow([CLASSES[i], *cm[i]]) for i in range(n)]
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"], "font.size": 11})
N = cm / np.maximum(cm.sum(1, keepdims=True), 1)
def save(name): plt.tight_layout(); plt.savefig(f"{REP}/{name}.png", dpi=170); plt.close()
plt.figure(figsize=(9, 8)); plt.imshow(N, cmap="Purples", vmin=0, vmax=1); plt.colorbar(label="Share of true class", shrink=.8); plt.xlabel("Predicted class number"); plt.ylabel("True class number"); plt.title(f"Confusion matrix, all {n} classes"); save("confusion_matrix_all")
ii = [i for i in np.argsort(-Sx) if CLASSES[i] not in FOOD101 and i != n - 1][:25]; ii = sorted(ii, key=lambda i: CLASSES[i]); q = N[np.ix_(ii, ii)]
plt.figure(figsize=(10.5, 9.5)); plt.imshow(q, cmap="Purples", vmin=0, vmax=1); lab = [CLASSES[i].replace("_", " ") for i in ii]; plt.xticks(range(len(ii)), lab, rotation=90); plt.yticks(range(len(ii)), lab)
[plt.text(b, a, f"{q[a, b]*100:.0f}", ha="center", va="center", fontsize=7.5, color="white" if q[a, b] > .5 else "black") for a in range(len(ii)) for b in range(len(ii)) if q[a, b] >= .02]
plt.xlabel("Predicted"); plt.ylabel("True"); plt.title("Confusion matrix (%), the 25 Indian foods with most test photos"); save("confusion_matrix_indian")
h = mt["history"]; e = np.arange(1, len(h["stage2"]) + 1); plt.figure(figsize=(6.5, 4)); plt.plot(range(1, len(h["stage1"]["val_accuracy"]) + 1), h["stage1"]["val_accuracy"], "o--", color="#c98a00", label="Stage 1, frozen network"); h["stage2"] and plt.plot(e, [a["val_acc"] for a in h["stage2"]], "o-", color="#4a2263", label="Stage 2, fine-tuning"); plt.xlabel("Epoch within stage"); plt.ylabel("Validation accuracy"); plt.legend(); plt.grid(alpha=.3); save("training_curve")
b = np.linspace(0, 1, 11); mid, acc = [], []
for a, d in zip(b, b[1:]):
    k = (conf >= a) & (conf < d + 1e-9)
    if k.sum() > 20: mid.append(conf[k].mean()); acc.append((pred == yt)[k].mean())
plt.figure(figsize=(5, 4.6)); plt.plot([0, 1], [0, 1], "k--", lw=1, label="Perfect calibration"); plt.plot(mid, acc, "o-", color="#4a2263", label="This model"); plt.xlabel("Stated confidence"); plt.ylabel("Actual accuracy"); plt.legend(); plt.grid(alpha=.3); save("calibration")

base = K.applications.EfficientNetV2B0(include_top=False, input_shape=(224, 224, 3)); mid_out = base.get_layer("block5e_add").output
K.Model(mid_out, base.get_layer("top_activation").output, name="upper").load_weights(f"{C}/upper.weights.h5")
i = K.Input((14, 14, 112)); x = K.layers.Conv2D(96, 3, padding="same", activation="relu")(K.layers.SpatialDropout2D(.1)(i)); x = K.layers.Conv2D(64, 3, padding="same", dilation_rate=3, activation="relu")(x)
x = K.layers.UpSampling2D(2, interpolation="bilinear")(x); x = K.layers.Conv2D(32, 3, padding="same", activation="relu")(x); mask = K.Model(i, K.layers.Conv2D(1, 1, activation="sigmoid")(x), name="mask_head"); mask.load_weights(f"{C}/mask.weights.h5")
feat = base.get_layer("top_activation").output; d = K.layers.Dense(n, name="logits"); lo = d(K.layers.GlobalAveragePooling2D(name="gap")(feat)); hd = np.load(f"{C}/head.npz"); d.set_weights([hd["arr_0"], hd["arr_1"]])
full = K.Model(base.input, [lo, feat, mask(mid_out)], name="nutrivision_food_model"); full.save(f"{OUT}/food_model.keras")
print(json.dumps({k: v for k, v in mt.items() if k not in ("history", "top_confusions")}, indent=1)); print([tuple(t.values()) for t in mt["top_confusions"]]); print("size MB", os.path.getsize(f"{OUT}/food_model.keras") / 1e6)
