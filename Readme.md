#How to Run
python -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:MODEL_MODE="demo"
python backend\app.py

# Colorectal ML — PHP + Angular + GitHub CI/CD

This teaching project implements the **Week 6 DevOps laboratory** architecture.

- Angular frontend: 24 fields inferred from the supplied training notebook (feature names preserved, including `Hemoglobin ` with a trailing space).
- PHP REST API used by Angular: `GET /health`, `GET /schema`, `POST /predict`.
- Flask REST API remains available separately for development and regression tests.
- CI: PHP API syntax and endpoint checks, plus Angular production build.
- GitHub Pages: static frontend ONLY, no hosted Python backend.

## Important: demo mode versus actual predictions

**By default `MODEL_MODE=real`.** The API loads the current saved model bundle from `backend/models/full_pipeline.pkl` and returns real model predictions. To use the safe UI/API demo mode, set `MODEL_MODE=demo` explicitly. The current model bundle contains `model`, `scaler`, `imputer`, and `features_list`; real mode supports this bundle format.

Copy trusted files to `backend/models/full_pipeline.pkl` and `backend/models/model_config.json` locally for future integration. The `.gitignore` excludes these files. To enable real inference after validating compatible dependency versions and correct feature encoding, set `MODEL_MODE=real` on the Flask process. Real mode must be verified with the actual model data contract before use.

**The frontend category options are only development placeholders.** Replace them with the exact encoder-compatible categories before enabling real inference. This app is not a clinical tool.

## Windows setup (project root in VS Code PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python backend\app.py
```

To run demo mode explicitly, set:

```powershell
$env:MODEL_MODE='demo'
python backend\app.py
```

The current saved artifact is a LogisticRegression model with the saved imputer and scaler. Its metadata is in `backend\models\model_config.json`.

Run from a second terminal:
```powershell
cd frontend
npm install
npm start
```

`npm install` generates `frontend/package-lock.json`; **commit that file** before triggering GitHub Actions. Node 24 and Angular 22 CLI are targeted. If `npm install` gives Angular peer-dependency errors, align Angular 22/TypeScript versions using the official Angular compatibility table and regenerate the lockfile. npm registry access is required on your machine.

Open `http://localhost:4200`.

## PHP backend for local frontend

The `php-backend` folder provides a PHP API with the same `/health`, `/schema`, and `/predict` endpoints. The Angular development proxy targets the PHP API on port 8000, so run both the PHP API and Angular locally to use the prediction form. The Flask backend remains available separately for development and tests.

The `.pkl` model contains Python/scikit-learn objects, so the PHP API uses the existing `.venv` Python interpreter to run inference. The model and config are copied to `php-backend\models`; as with the original Flask model files, these local artifacts are excluded from Git.

From the project root, start the PHP API on port 8000:

```powershell
php php-backend\app.php
```

PHP must be installed and available as `php` in PowerShell. The PHP API always uses real inference through `.venv\Scripts\python.exe`; see [php-backend/README.md](./php-backend/README.md) for details.

Third terminal from root:
```powershell
$env:MODEL_MODE='demo'
python -m pytest -q backend\tests
curl.exe --noproxy "*" http://127.0.0.1:5000/health
curl.exe --noproxy "*" http://localhost:4200/api/health
```

## CI/CD and GitHub Pages

1. Run `npm install` inside `frontend` so a real `package-lock.json` exists. Build locally using `npm run build`.
2. Create a root repository, review `.gitignore`, `git add .`, `git commit -m "Initial ML DevOps app"`.
3. Create empty GitHub repository and `git remote add origin <HTTPS_URL>`; `git push -u origin main`.
4. On GitHub go to Settings → Pages → Source → **GitHub Actions**.
5. In Actions, confirm **Full-stack CI**, **Integration E2E** (Docker Compose + browser prediction check), and **Deploy Angular to GitHub Pages** succeed. Pages deployment runs only after Integration E2E passes on `main`; Pages deploys only the static UI with prediction disabled.
6. The workflows use the Angular output at `frontend/dist/frontend/browser`. Pages deploys only the static UI with prediction disabled.

## Endpoints

- `GET /health`: returns API mode, feature count, and model readiness.
- `GET /schema`: returns feature metadata.
- `POST /predict`: expects exactly all 24 feature names; returns HTTP 400 for missing/extra/invalid fields. In demo mode, HTTP 200 returns demo status without a prediction.

## Docker Compose

The PHP backend image includes Python and the pinned model-inference dependencies because the PHP API runs `inference.py` as a local process. The Angular image serves the production build with Nginx and proxies `/api` requests to the PHP service over a custom bridge network.

Copy `.env.example` to `.env`, then build and start both services from the repository root:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Open `http://localhost:8080`. Use `docker compose ps` and `docker compose logs -f` to inspect the services; stop them with `docker compose down`. Set `IMAGE_TAG` in `.env` to version the locally built images. The Docker backend requires the model files under `php-backend\models`.

## Lab submission items

Code repository; local Flask health/POST responses; passing pytest; Angular form/result screenshot (demo mode must be labeled); GitHub Actions URLs; Angular build artifact; GitHub Pages URL; environment/technical report; screenshots. Live model prediction evidence is **pending** until model integration works and is separately verified.
