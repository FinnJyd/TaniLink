from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data" / "processed"
MODEL_PATH = ROOT_DIR / "models" / "ml_deal.joblib"

GRADE_RANK = {"A": 3, "B": 2, "C": 1}

CAT_COLS = ["buyer_type", "quality_strictness", "product_listing", "packaging"]
NUM_COLS = [
    "same_product", "qty_ratio", "meets_min_order", "grade_diff", "price_ratio",
    "price_vs_market_pct", "same_area", "distance_km", "within_max_distance",
    "est_transport_cost_per_kg", "can_deliver_flag", "delivery_required_flag",
    "delivery_gap", "payment_gap_days", "harvest_age_days", "date_diff_days",
    "is_perishable_ventilated",
]

TARGET = "matched"


def train_model():
    df = pd.read_csv(DATA_DIR / "ml_interactions_dataset.csv")
    X, y = df[CAT_COLS + NUM_COLS], df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    candidates = {
        "LogisticRegression": LogisticRegression(max_iter=2000),
        "RandomForest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=5, random_state=42
        ),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    pipelines, scores = {}, {}
    for name, clf in candidates.items():
        prep = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
            ("num", StandardScaler(), NUM_COLS),
        ])
        pipelines[name] = Pipeline([("prep", prep), ("clf", clf)])
        scores[name] = cross_val_score(
            pipelines[name], X_train, y_train, cv=cv, scoring="roc_auc"
        ).mean()

    best = max(scores, key=scores.get)
    model = pipelines[best].fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    metrics = {
        "model": best,
        "cv_roc_auc": {k: round(float(v), 4) for k, v in scores.items()},
        "test_accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "test_f1": round(float(f1_score(y_test, pred)), 4),
        "test_roc_auc": round(float(roc_auc_score(y_test, proba)), 4),
    }
    artifact = {"model": model, "metrics": metrics}
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)
    return artifact



def _load_artifact():

    if MODEL_PATH.exists():
        try:
            artifact = joblib.load(MODEL_PATH)
            return artifact

        except Exception as e:
            print("Model lama tidak kompatibel:", e)
            print("Menyiapkan training ulang model...")

            # Simpan model lama sebagai cadangan
            backup_path = MODEL_PATH.with_suffix(".joblib.bak")

            if backup_path.exists():
                backup_path.unlink()

            MODEL_PATH.replace(backup_path)

    print("Melatih model Machine Learning baru...")

    return train_model()


def _load_tables():
    requests = pd.read_csv(DATA_DIR / "buyer_requests_clean.csv")
    routes = pd.read_csv(DATA_DIR / "logistics_routes_clean.csv")
    listings = pd.read_csv(DATA_DIR / "listings_clean.csv")
    return requests, routes, listings


def _build_row(farmer, req, routes, listings, overrides):
    f = {**farmer, **overrides}

    route = routes[(routes["origin_area"] == f["area"]) &
                   (routes["dest_area"] == req["target_area"])]
    route = route.sort_values("distance_km")
    if route.empty:
        distance, transport = 300, 2000  # asumsi bila rute tidak ada
    else:
        distance = route["distance_km"].iloc[0]
        transport = route["est_transport_cost_per_kg"].iloc[0]

    ref = listings[(listings["product"] == f["product"]) &
                   (listings["area"] == f["area"])]["ref_price_per_kg"]
    if ref.empty:
        ref = listings[listings["product"] == f["product"]]["ref_price_per_kg"]
    ref_price = ref.median() if not ref.empty else f["price_per_kg"]

    available = pd.to_datetime(f.get("available_date") or date.today())
    deliver = int(bool(f.get("can_deliver", False)))
    required = int(req["delivery_required_flag"])
    term = f.get("payment_term_days", req["payment_term_days"])
    perishable = f["product"] in (
        "Cabai Merah Besar", "Tomat", "Kentang", "Mangga Arumanis", "Pisang Cavendish"
    )

    return {
        "buyer_type": req["buyer_type"],
        "quality_strictness": req["quality_strictness"],
        "product_listing": f["product"],
        "packaging": f["packaging"],
        "same_product": int(f["product"] == req["product"]),
        "qty_ratio": f["quantity_kg"] / max(1, req["needed_kg"]),
        #form petani tidak punya min order, jadi dianggap selalu terpenuhi
        "meets_min_order": 1,
        "grade_diff": GRADE_RANK[f["grade"]] - int(req["min_grade_rank"]),
        "price_ratio": f["price_per_kg"] / max(1, req["max_price_per_kg"]),
        "price_vs_market_pct": (f["price_per_kg"] / ref_price - 1) * 100,
        "same_area": int(f["area"] == req["target_area"]),
        "distance_km": distance,
        "within_max_distance": int(distance <= req["max_distance_km"]),
        "est_transport_cost_per_kg": transport,
        "can_deliver_flag": deliver,
        "delivery_required_flag": required,
        "delivery_gap": int(required == 1 and deliver == 0),
        "payment_gap_days": term - f.get("preferred_payment_days", 3),
        "harvest_age_days": f.get("harvest_age_days", 1),
        "date_diff_days": (available - pd.to_datetime(req["needed_date"])).days,
        "is_perishable_ventilated": int(perishable and "Keranjang" in f["packaging"]),
    }


def _factors(row):
    checks = [
        (row["price_ratio"] <= 1, "Harga masuk anggaran buyer",
         "Harga di atas anggaran buyer"),
        (row["qty_ratio"] >= 1, "Stok mencukupi", "Stok kurang dari kebutuhan"),
        (row["grade_diff"] >= 0, "Grade memenuhi standar",
         "Grade di bawah permintaan"),
        (row["delivery_gap"] == 0, "Syarat pengantaran terpenuhi",
         "Buyer wajib diantar"),
        (row["within_max_distance"] == 1, "Jarak dalam batas buyer",
         "Jarak melebihi batas buyer"),
        (row["payment_gap_days"] <= 0, "Tempo bayar cocok",
         "Tempo bayar lebih lama dari harapan"),
    ]
    positive = [good for ok, good, _ in checks if ok]
    negative = [bad for ok, _, bad in checks if not ok]
    return positive, negative


def _score(farmer, requests_df, overrides):
    model = _load_artifact()["model"]
    _, routes, listings = _load_tables()
    rows = [_build_row(farmer, req, routes, listings, overrides)
            for _, req in requests_df.iterrows()]
    proba = model.predict_proba(pd.DataFrame(rows))[:, 1]

    results = []
    for (_, req), row, p in zip(requests_df.iterrows(), rows, proba):
        positive, negative = _factors(row)
        results.append({
            "request_id": req["request_id"],
            "buyer_id": req["buyer_id"],
            "buyer_name": req["buyer_name"],
            "buyer_type": req["buyer_type"],
            "area": req["target_area"],
            "needed_kg": int(req["needed_kg"]),
            "min_grade": req["min_grade"],
            "max_price_per_kg": int(req["max_price_per_kg"]),
            "payment_term_days": int(req["payment_term_days"]),
            "probability": round(float(p) * 100, 1),
            "positive_factors": positive,
            "negative_factors": negative,
        })
    return results


def rank_buyers(farmer_input, top_k=5):
    requests, _, _ = _load_tables()
    candidates = requests[requests["product"] == farmer_input["product"]]
    if candidates.empty:
        return {"total_candidates": 0, "buyers": []}
    results = _score(farmer_input, candidates, {})
    results.sort(key=lambda r: r["probability"], reverse=True)
    return {"total_candidates": len(results), "buyers": results[:top_k]}


def simulate_what_if(farmer_input, request_id, overrides):
    requests, _, _ = _load_tables()
    target = requests[requests["request_id"] == request_id]
    if target.empty:
        raise ValueError(f"request_id {request_id} tidak ditemukan")
    before = _score(farmer_input, target, {})[0]
    after = _score(farmer_input, target, overrides)[0]
    return {
        "request_id": request_id,
        "before": before,
        "after": after,
        "delta": round(after["probability"] - before["probability"], 1),
    }


if __name__ == "__main__":
    print(train_model()["metrics"])
    contoh = {
        "product": "Cabai Merah Besar", "area": "Kediri", "grade": "B",
        "packaging": "Keranjang Bambu Berventilasi", "quantity_kg": 400,
        "price_per_kg": 30000, "can_deliver": False,
    }
    hasil = rank_buyers(contoh)
    for b in hasil["buyers"]:
        print(b["request_id"], b["buyer_name"], b["probability"])
    rid = hasil["buyers"][0]["request_id"]
    sim = simulate_what_if(contoh, rid, {"price_per_kg": 36000})
    print("delta:", sim["delta"])