# Training the model

The trained model is already in `models/`. Follow this only to retrain it. Google Colab with a GPU is the easy way: open `NutriVision_Training.ipynb`.

Run in this folder, in order:

| Step | Command | What it does |
|---|---|---|
| 0 | `python 0_download_data.py` | Downloads the datasets (about 9 GB) |
| 1 | `python 1_extract_features.py` | Resizes and augments photos, runs the frozen lower network once, caches the result |
| 2 | `python 2_train.py` | Splits the data, trains the classifier, fine-tunes the upper network |
| 3 | `python 3_train_mask.py` | Trains the food / background mask |
| 3b | `python 3b_plate_views.py` | Makes extra training pictures of food in bowls and on plates |
| 3c | `python 3c_real_plates.py` | Reads the labelled dishes from real thali photos (`plate_labels.json`) |
| 3d | `python 3d_train_with_plates.py` | Trains the classifier again with both |
| 4 | `python 4_export_evaluate.py` | Writes `models/food_model.keras`, metrics and figures |

Needs the packages in `requirements.txt` plus `pyarrow scikit-learn matplotlib`.

`build_nutrition.py` rebuilds `app/data/nutrition.csv`. It needs two reference downloads inside a `ref` folder next to it (paths are in `nut_look.py`): USDA FNDDS CSV (fdc.nal.usda.gov) and the Indian Nutrient Databank (github.com/lindsayjaacks), plus `openpyxl`.
