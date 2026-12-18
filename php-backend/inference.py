import json
import math
import sys
import traceback
from pathlib import Path

import joblib
import pandas as pd


BASE = Path(__file__).resolve().parent
FEATURES_META = json.loads((BASE / "feature_schema.json").read_text(encoding="utf-8"))
FEATURES = [feature["name"] for feature in FEATURES_META]


def fail(message, exit_code):
    sys.stdout.write(json.dumps({"error": message, "mode": "real"}))
    raise SystemExit(exit_code)


def prepare_model_input(body, model):
    if not isinstance(model, dict):
        return pd.DataFrame([[body[name] for name in FEATURES]], columns=FEATURES)

    if model.get("features_list") != FEATURES:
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
            try:
                number = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid numeric value: {name}") from None
            if not math.isfinite(number):
                raise ValueError(f"Invalid numeric value: {name}")
            encoded[name] = number

    frame = pd.DataFrame([[encoded[name] for name in FEATURES]], columns=FEATURES)
    imputed = model["imputer"].transform(frame)
    return model["scaler"].transform(imputed)


def main():
    try:
        body = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        fail("Expected JSON object", 3)
    if not isinstance(body, dict):
        fail("Expected JSON object", 3)

    missing = [feature for feature in FEATURES if feature not in body]
    extra = [feature for feature in body if feature not in FEATURES]
    if missing or extra:
        sys.stdout.write(json.dumps({
            "error": "Input schema mismatch",
            "missing": missing,
            "extra": extra,
        }))
        raise SystemExit(3)

    try:
        model_bundle = joblib.load(BASE / "models" / "full_pipeline.pkl")
        config = json.loads((BASE / "models" / "model_config.json").read_text(encoding="utf-8"))
        threshold = float(config["optimal_threshold"])
    except Exception:
        traceback.print_exc(file=sys.stderr)
        fail("Model unavailable; check Python dependencies and model files", 2)

    try:
        model_input = prepare_model_input(body, model_bundle)
        estimator = model_bundle["model"] if isinstance(model_bundle, dict) else model_bundle
        if hasattr(estimator, "predict_proba"):
            probabilities = [float(value) for value in estimator.predict_proba(model_input)[0]]
            prediction = int(probabilities[1] >= threshold) if len(probabilities) == 2 else int(estimator.predict(model_input)[0])
            result = {
                "prediction": prediction,
                "probabilities": probabilities,
                "task": "classification",
                "threshold": threshold,
                "mode": "real",
                "disclaimer": "Research/teaching prototype only; not a medical diagnosis.",
            }
        else:
            raw = estimator.predict(model_input)[0]
            prediction = raw.item() if hasattr(raw, "item") else raw
            result = {
                "prediction": prediction,
                "task": "classification",
                "mode": "real",
                "disclaimer": "Research/teaching prototype only; not a medical diagnosis.",
            }
    except ValueError as exc:
        fail(str(exc), 3)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        fail("Model inference failed; verify the saved feature schema and preprocessing", 4)

    sys.stdout.write(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
