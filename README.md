# NutriVision: Food Recognition and Calorie Estimation Using AI

A web app that recognises food in a photo, estimates portion, calories, protein, carbohydrates, fat and fibre, and keeps a meal diary.

**Stack:** Flask, MySQL, TensorFlow/Keras (EfficientNetV2-B0), ONNX Runtime (YOLOX-S), OpenCV, HTML/CSS/JavaScript, Chart.js.

## Run it

You need Python 3.10 to 3.13 (64-bit) and MySQL 8 or later.

1. Open this folder in VS Code and open a terminal.
2. Create an environment and install the packages:

   Windows
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   macOS / Linux
   ```
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Create the database. Log in with `mysql -u root -p`, then run (choose your own password):
   ```sql
   SOURCE database/schema.sql;
   CREATE USER 'nutrivision_app'@'localhost' IDENTIFIED BY 'your-password';
   GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, REFERENCES, INDEX ON nutrivision.* TO 'nutrivision_app'@'localhost';
   ```
4. Copy `.env.example` to `.env`. Set `DB_PASSWORD`, and set `SECRET_KEY` to the output of
   `python -c "import secrets; print(secrets.token_hex(32))"`
5. Load the nutrition data, then start the site:
   ```
   python -m flask --app run init-db
   python run.py
   ```
6. Open http://127.0.0.1:5000 and create an account. The first analysis takes a few extra seconds while the model loads.

**No MySQL yet?** Put `DATABASE_URL=sqlite:///demo.db` in `.env` to try the site without it. Use MySQL for the project itself.

## Test it

```
python -m pytest -q
```
Tests use a temporary SQLite database. To test on MySQL, set `TEST_DATABASE_URL` to an **empty** database, because its tables are dropped.

## Folders

| Folder | Contents |
|---|---|
| `app/` | Flask app: `auth.py`, `api.py`, `pages.py`, `models.py`, `services/` (recognition, detection, portion, nutrition), `templates/`, `static/` |
| `app/data/nutrition.csv` | Nutrition table with a source for every food |
| `database/schema.sql` | MySQL schema |
| `ml/` | Training scripts and Colab notebook |
| `models/` | Trained model, class list, metrics |
| `docs/` | Project report, presentation, diagrams, evaluation data |
| `tests/` | Automated tests |

## API

| Method and path | Purpose |
|---|---|
| POST `/api/register`, `/api/login`, `/api/logout` | Account and session |
| GET, PATCH, DELETE `/api/me` | Profile and goals, delete account |
| POST `/api/analyze-food` | Analyse a photo (form field `image`) |
| POST `/api/analyze-region` | Classify one boxed area |
| POST `/api/estimate-portion` | Weights from a reference length |
| GET `/api/foods?q=` | Search the nutrition table |
| POST `/api/meals`, GET, DELETE `/api/meals/{id}` | Save, read, delete a meal |
| PUT `/api/meal-items/{id}` | Correct a food or weight |
| GET `/api/meal-history`, `/api/nutrition-summary`, `/api/export.csv` | History, summaries, download |

Requests that change data need the CSRF token from the page in an `X-CSRFToken` header.

## Going online

Serve with `waitress-serve --call run:create_app` behind HTTPS and set `COOKIE_SECURE=1`. Phone cameras only work over HTTPS (or on localhost). Schedule `python -m flask --app run sweep-uploads` daily to delete photos that were analysed but never saved.

## Credits and licences

Food-101 (Bossard et al., 2014), Indian Food Classification by SohlHealth (CC BY 4.0), snow3751/Indian_food_images (no licence stated, so check before commercial use), FoodSeg103 (Apache 2.0), COCO 2017, YOLOX (Apache 2.0), USDA FNDDS 2021-2023 (public domain), Indian Nutrient Databank, Chart.js (MIT), Baloo 2 and Mukta fonts (OFL).
