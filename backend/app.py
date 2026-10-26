"""Teaching API. Mock responses are NEVER real model predictions."""
from pathlib import Path
import json
import os
import joblib
import pandas as pd
from flask import Flask, jsonify, request

BASE = Path(__file__).resolve().parent
FEATURES_META = json.loads((BASE / "feature_schema.json").read_text(encoding="utf-8"))
FEATURES = [f["name"] for f in FEATURES_META]
MODE = os.getenv("MODEL_MODE", "real").lower()  # demo | real
app = Flask(__name__)
MODEL = None
THRESHOLD = None
MODEL_ERROR = None

if MODE == "real":
    try:
        MODEL = joblib.load(BASE / "models" / "full_pipeline.pkl")
        cfg = json.loads((BASE / "models" / "model_config.json").read_text(encoding="utf-8"))
        THRESHOLD = float(cfg["optimal_threshold"])
    except Exception as exc:
        MODEL_ERROR = f"{type(exc).__name__}: {exc}"

def _prepare_model_input(body):
    if not isinstance(MODEL, dict):
        return pd.DataFrame([[body[name] for name in FEATURES]], columns=FEATURES)

    model_features = MODEL.get("features_list")
    if model_features != FEATURES:
        raise ValueError("Saved model feature order does not match feature_schema.json")

    encoded = {}
    for feature in FEATURES_META:
        name = feature["name"]
        value = body[name]
        if feature["kind"] == "category":
            options = feature.get("options") or []
            if value not in options:
                raise ValueError(f"Invalid category for {name}")
            encoded[name] = sorted(options).index(value)
        else:
            encoded[name] = float(value)

    frame = pd.DataFrame([[encoded[name] for name in FEATURES]], columns=FEATURES)
    imputed = MODEL["imputer"].transform(frame)
    return MODEL["scaler"].transform(imputed)

@app.get("/health")
def health():
    return jsonify(status="ok" if MODE == "demo" or MODEL is not None else "model_unavailable",
                   mode=MODE, features=len(FEATURES), model_ready=MODEL is not None), (200 if MODE == "demo" or MODEL is not None else 503)

@app.get("/schema")
def schema():
    return jsonify(features=FEATURES_META, mode=MODE)

@app.post("/predict")
def predict():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Expected JSON object"), 400
    missing = [f for f in FEATURES if f not in body]
    extra = [f for f in body if f not in FEATURES]
    if missing or extra:
        return jsonify(error="Input schema mismatch", missing=missing, extra=extra), 400
    for feature in FEATURES_META:
        value = body[feature["name"]]
        if value is None or value == "":
            return jsonify(error=f"Required input: {feature['name']}"), 400
        if feature["kind"] == "number":
            try:
                number = float(value)
                import math
                if not math.isfinite(number): raise ValueError()
            except (ValueError, TypeError):
                return jsonify(error=f"Invalid numeric value: {feature['name']}"), 400
    if MODE == "demo":
        return jsonify(prediction=None, probabilities=None, task="classification", mode="demo",
                       disclaimer="DEMO MODE: form and API are working; no ML prediction was performed.")
    if MODEL is None:
        return jsonify(error="Model unavailable; check server logs and installed versions", mode="real"), 503
    try:
        model_input = _prepare_model_input(body)
        estimator = MODEL["model"] if isinstance(MODEL, dict) else MODEL
        if hasattr(estimator, "predict_proba"):
            prob = [float(x) for x in estimator.predict_proba(model_input)[0]]
            prediction = int(prob[1] >= THRESHOLD) if len(prob) == 2 else int(estimator.predict(model_input)[0])
            return jsonify(prediction=prediction, probabilities=prob, task="classification",
                           threshold=THRESHOLD, mode="real", disclaimer="Research/teaching prototype only; not a medical diagnosis.")
        raw = estimator.predict(model_input)[0]
        prediction = raw.item() if hasattr(raw, "item") else raw
        return jsonify(prediction=prediction, task="classification", mode="real",
                       disclaimer="Research/teaching prototype only; not a medical diagnosis.")
    except ValueError as exc:
        return jsonify(error=str(exc), mode="real"), 400
    except Exception:
        app.logger.exception("Model inference failed")
        return jsonify(error="Model inference failed; verify saved feature schema and preprocessing", mode="real"), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
