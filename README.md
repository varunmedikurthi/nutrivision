# NutriVision: Food Recognition and Calorie Estimation Using AI

A web app that recognises food in a photo, estimates portion, calories, protein, carbohydrates, fat and fibre, and keeps a meal diary.

**Stack:** Angular 22 (TypeScript), FastAPI (Python), PostgreSQL, TensorFlow/Keras (EfficientNetV2-B0), ONNX Runtime (YOLOX-S), OpenCV, Chart.js.

## Run it

You need 64-bit Python 3.10 to 3.13 and PostgreSQL 14 or later. Node.js is **not** needed to run the site, because the built Angular files are included in `app/web`.

1. Open this folder in VS Code and open a terminal (on Windows choose Command Prompt).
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
3. Set up the database. The script asks for the password you chose for the `postgres` user when installing PostgreSQL:
   ```
   python setup_postgres.py
   ```
4. Start the site:
   ```
   python run.py
   ```
5. Open http://127.0.0.1:8000 and create an account. The first analysis takes a few extra seconds while the model loads.

The API documentation is at http://127.0.0.1:8000/api/docs

**No PostgreSQL yet?** Copy `.env.example` to `.env`, set `SECRET_KEY`, add `DATABASE_URL=sqlite:///demo.db`, then run `python -m app.seed` and `python run.py`.

## Change the frontend

This needs Node.js 22.22 or 24.15 or later.

```
cd frontend
npm install
npm start          (development site on http://localhost:4200, with python run.py running in another terminal)
npm run build      (writes the finished site to app/web)
```

## Test it

```
python -m pytest -q
```
Frontend tests (need Node.js), from the `frontend` folder: `npm install`, then `npm test`.

Tests use a temporary SQLite database. To test on PostgreSQL, set `TEST_DATABASE_URL` to an **empty** database, because its tables are dropped.

## Folders

| Folder | Contents |
|---|---|
| `frontend/` | Angular source. Every component has its own folder with `.html`, `.css`, `.ts` and `.spec.ts` files: `src/app/pages` (one per page), `src/app/components` (header, footer, dialogs, charts...), `src/app/services`, `src/app/shared` |
| `app/` | FastAPI app: `main.py`, `routers/`, `schemas.py`, `models.py`, `services/` (recognition, detection, portion, nutrition) |
| `app/web/` | The built Angular site that FastAPI serves |
| `app/data/nutrition.csv` | Nutrition table with a source for every food |
| `database/schema.sql` | PostgreSQL schema |
| `ml/` | Training scripts and Colab notebook |
| `models/` | Trained model, class list, metrics |
| `docs/` | Project report, presentation, diagrams, evaluation data |
| `tests/` | Automated tests |

## API

| Method and path | Purpose |
|---|---|
| POST `/api/register`, `/api/login`, `/api/logout` | Account and session |
| GET `/api/session` | Who is logged in |
| PATCH, DELETE `/api/me` | Profile and goals, delete account |
| POST `/api/analyze-food` | Analyse a photo (form field `image`) |
| POST `/api/analyze-region` | Classify one boxed area |
| POST `/api/estimate-portion` | Weights from a reference length |
| GET `/api/foods?q=` | Search the nutrition table |
| POST `/api/meals`, GET, DELETE `/api/meals/{id}` | Save, read, delete a meal |
| PUT `/api/meal-items/{id}` | Correct a food or weight |
| GET `/api/meal-history`, `/api/nutrition-summary`, `/api/export.csv` | History, summaries, download |

Requests that change data need the value of the `XSRF-TOKEN` cookie in an `X-XSRF-TOKEN` header. Angular does this by itself.

## Going online

Run `uvicorn app.main:create_app --factory` behind HTTPS and set `COOKIE_SECURE=1`. Phone cameras only work over HTTPS (or on localhost). Photos that were analysed but never saved are deleted when the server starts.

## Credits and licences

Food-101 (Bossard et al., 2014), Indian Food Classification by SohlHealth (CC BY 4.0), snow3751/Indian_food_images (no licence stated, so check before commercial use), FoodSeg103 (Apache 2.0), COCO 2017, YOLOX (Apache 2.0), USDA FNDDS 2021-2023 (public domain), Indian Nutrient Databank, Angular, FastAPI and Chart.js (MIT), Baloo 2 and Mukta fonts (OFL).
