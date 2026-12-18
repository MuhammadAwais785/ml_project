# PHP API backend

This is a separate API and does not replace or modify the Flask backend. It exposes the same `GET /health`, `GET /schema`, and `POST /predict` endpoints. PHP 7.4 or newer must be installed and available as `php` in PowerShell.

The model file is a Python pickle containing scikit-learn objects, so PHP cannot load it natively. The PHP API validates requests and delegates real model inference to `inference.py` using the project's existing `.venv`. Keep `models/full_pipeline.pkl` and `models/model_config.json` in this folder.

If the local model files are missing, copy them from the Flask backend from the project root:

```powershell
New-Item -ItemType Directory -Force php-backend\models | Out-Null
Copy-Item backend\models\full_pipeline.pkl php-backend\models\
Copy-Item backend\models\model_config.json php-backend\models\
```

## Run on Windows

From the project root, start the PHP API in real-model mode:

```powershell
php php-backend\app.php
```

By default, the API uses real inference and the Python executable at `.venv\Scripts\python.exe`. Set `PYTHON_BIN` if the virtual environment is elsewhere:

```powershell
$env:PYTHON_BIN='D:\path\to\python.exe'
```

Test the endpoints from another terminal:

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe http://127.0.0.1:8000/schema
```

The Angular development proxy in `frontend\proxy.conf.json` targets this PHP API on port 8000. Restart the Angular dev server after changing the proxy configuration.
