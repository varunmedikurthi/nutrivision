"""Step 0 - download every dataset used for training (about 9 GB) into ../../data, or $DATA."""
import concurrent.futures as cf, json, os, tarfile, urllib.parse, urllib.request
from classes import SNOW
D = os.environ.get("DATA", "../../data"); HF = "https://huggingface.co/datasets/"
os.makedirs(f"{D}/hf", exist_ok=True)

def get(url, path):
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    print("downloading", path, flush=True); urllib.request.urlretrieve(url, path + ".part"); os.replace(path + ".part", path)

get("https://data.vision.ee.ethz.ch/cvl/food-101.tar.gz", f"{D}/food-101.tar.gz")
S3 = "https://s3.amazonaws.com/images.cocodataset.org/"
get(S3 + "zips/val2017.zip", f"{D}/coco.zip"); get(S3 + "annotations/annotations_trainval2017.zip", f"{D}/cocoann.zip")
for f in ("train-00000-of-00003", "train-00001-of-00003", "train-00002-of-00003", "validation-00000-of-00001", "test-00000-of-00001"):
    get(f"{HF}SohlHealth/enhanced-indian-food-classification/resolve/main/data/{f}.parquet", f"{D}/hf/sohl-{f}.parquet")
for f in ("train-00000-of-00003", "train-00001-of-00003", "validation-00000-of-00001"):
    get(f"{HF}EduardoPacheco/FoodSeg103/resolve/main/data/{f}.parquet", f"{D}/hf/seg-{f}.parquet")
files = [s["rfilename"] for s in json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/snow3751/Indian_food_images"))["siblings"]]
files = [f for f in files if f.split("/")[0] in SNOW and f.lower().endswith((".jpg", ".jpeg", ".png"))]
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(lambda f: get(f"{HF}snow3751/Indian_food_images/resolve/main/" + urllib.parse.quote(f), f"{D}/snow/{f}"), files))
if not os.path.exists(f"{D}/food101_meta.json"):
    out = {}
    with tarfile.open(f"{D}/food-101.tar.gz", "r|gz") as t:
        for m in t:
            if m.name.endswith(("meta/train.json", "meta/test.json")) and "/._" not in m.name: out[m.name.split("/")[-1][:-5]] = json.load(t.extractfile(m))
    json.dump(out, open(f"{D}/food101_meta.json", "w"))
print("all data ready")
