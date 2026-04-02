# model.py — FreshGuard AI: ML Expiry Prediction Engine
# Uses scikit-learn DecisionTreeRegressor to predict food expiry days

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from sklearn.preprocessing import LabelEncoder
import pickle
import os

# ─────────────────────────────────────────────
# REALISTIC TRAINING DATA
# ─────────────────────────────────────────────

TRAINING_DATA = [
    # (food_type, storage_type, temperature_C, expiry_days)
    ("Milk",          "fridge",   4,   7),
    ("Milk",          "room",     25,  1),
    ("Milk",          "freezer",  -18, 90),
    ("Bread",         "room",     25,  5),
    ("Bread",         "fridge",   4,   10),
    ("Bread",         "freezer",  -18, 90),
    ("Chicken",       "fridge",   4,   3),
    ("Chicken",       "freezer",  -18, 270),
    ("Chicken",       "room",     25,  1),
    ("Apples",        "fridge",   4,   30),
    ("Apples",        "room",     25,  7),
    ("Spinach",       "fridge",   4,   5),
    ("Spinach",       "room",     25,  2),
    ("Rice",          "room",     25,  365),
    ("Rice",          "fridge",   4,   180),
    ("Eggs",          "fridge",   4,   21),
    ("Eggs",          "room",     25,  7),
    ("Cheese",        "fridge",   4,   21),
    ("Cheese",        "freezer",  -18, 180),
    ("Yogurt",        "fridge",   4,   14),
    ("Yogurt",        "room",     25,  1),
    ("Butter",        "fridge",   4,   30),
    ("Butter",        "freezer",  -18, 365),
    ("Tomatoes",      "room",     25,  7),
    ("Tomatoes",      "fridge",   4,   14),
    ("Carrots",       "fridge",   4,   28),
    ("Carrots",       "room",     25,  5),
    ("Bananas",       "room",     25,  5),
    ("Bananas",       "fridge",   4,   7),
    ("Strawberries",  "fridge",   4,   5),
    ("Strawberries",  "room",     25,  2),
    ("Beef",          "fridge",   4,   4),
    ("Beef",          "freezer",  -18, 270),
    ("Fish",          "fridge",   4,   2),
    ("Fish",          "freezer",  -18, 180),
    ("Pasta",         "room",     25,  365),
    ("Pasta",         "fridge",   4,   3),   # cooked
    ("Cereal",        "room",     25,  180),
    ("Juice",         "fridge",   4,   7),
    ("Juice",         "room",     25,  1),
    ("Lettuce",       "fridge",   4,   7),
    ("Lettuce",       "room",     25,  2),
    ("Cucumber",      "fridge",   4,   10),
    ("Cucumber",      "room",     25,  4),
    ("Onions",        "room",     25,  60),
    ("Onions",        "fridge",   4,   30),
    ("Potatoes",      "room",     25,  30),
    ("Potatoes",      "fridge",   4,   60),
    ("Mushrooms",     "fridge",   4,   7),
    ("Mushrooms",     "room",     25,  2),
]

# ─────────────────────────────────────────────
# ENCODERS (module-level so they persist)
# ─────────────────────────────────────────────

food_encoder    = LabelEncoder()
storage_encoder = LabelEncoder()

MODEL_PATH = "freshguard_model.pkl"


def _build_dataframe():
    """Convert training data list into a pandas DataFrame."""
    df = pd.DataFrame(
        TRAINING_DATA,
        columns=["food_type", "storage_type", "temperature", "expiry_days"]
    )
    return df


def train_model():
    """
    Train a DecisionTreeRegressor on the dummy food dataset.
    Saves the model to disk and returns (model, food_enc, storage_enc).
    """
    df = _build_dataframe()

    # Fit encoders on all known values
    food_encoder.fit(df["food_type"])
    storage_encoder.fit(df["storage_type"])

    # Feature engineering
    X = np.column_stack([
        food_encoder.transform(df["food_type"]),
        storage_encoder.transform(df["storage_type"]),
        df["temperature"].values
    ])
    y = df["expiry_days"].values

    model = DecisionTreeRegressor(max_depth=8, random_state=42)
    model.fit(X, y)

    # Persist everything needed for inference
    payload = {
        "model":           model,
        "food_classes":    food_encoder.classes_.tolist(),
        "storage_classes": storage_encoder.classes_.tolist(),
    }
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(payload, f)

    return model, food_encoder, storage_encoder


def _load_model():
    """Load the trained model from disk (trains if not found)."""
    if not os.path.exists(MODEL_PATH):
        train_model()

    with open(MODEL_PATH, "rb") as f:
        payload = pickle.load(f)

    model = payload["model"]
    food_encoder.classes_    = np.array(payload["food_classes"])
    storage_encoder.classes_ = np.array(payload["storage_classes"])
    return model


def predict_expiry(food: str, storage: str, temperature: float = None) -> int:
    """
    Predict the number of days a food item will stay fresh.

    Parameters
    ----------
    food        : Food name (e.g. "Milk")
    storage     : Storage type — "fridge" | "room" | "freezer"
    temperature : Temperature in °C (defaults per storage if None)

    Returns
    -------
    Predicted expiry days (int)
    """
    # Default temperatures per storage type
    default_temps = {"fridge": 4, "room": 22, "freezer": -18}
    if temperature is None:
        temperature = default_temps.get(storage.lower(), 22)

    model = _load_model()

    # Handle unknown food types gracefully — use closest known or default
    known_foods    = food_encoder.classes_.tolist()
    known_storages = storage_encoder.classes_.tolist()

    food_key    = food    if food    in known_foods    else "Rice"
    storage_key = storage if storage in known_storages else "room"

    food_enc    = food_encoder.transform([food_key])[0]
    storage_enc = storage_encoder.transform([storage_key])[0]

    X = np.array([[food_enc, storage_enc, float(temperature)]])
    days = int(round(model.predict(X)[0]))
    return max(1, days)   # at least 1 day


def get_known_foods() -> list:
    """Return list of food types the model was trained on."""
    try:
        _load_model()
        return sorted(food_encoder.classes_.tolist())
    except Exception:
        return [row[0] for row in TRAINING_DATA]


# ─────────────────────────────────────────────
# QUICK SELF-TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("Training model …")
    train_model()
    tests = [
        ("Milk",    "fridge",  4),
        ("Chicken", "freezer", -18),
        ("Bread",   "room",    25),
        ("Apples",  "fridge",  4),
    ]
    for food, storage, temp in tests:
        days = predict_expiry(food, storage, temp)
        print(f"  {food:12s} | {storage:7s} | {temp:4}°C → {days} days")
