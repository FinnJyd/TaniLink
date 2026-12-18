"""
Modul inferensi ML Regresi Estimasi Harga Wajar untuk TaniLink.

Memuat artefak model kuantil (`models/ml_price.joblib`) yang dilatih di
`notebooks/ml_price.ipynb` dan menyediakan fungsi `predict_fair_price`
tanpa kode antarmuka Streamlit agar mudah diintegrasikan ke `app.py`.

Catatan: Seluruh prediksi berbasis data sintetis untuk demonstrasi.
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data" / "processed"
DEFAULT_MODEL_PATH = ROOT_DIR / "models" / "ml_price.joblib"
GRADE_RANK = {"A": 3, "B": 2, "C": 1}
_ARTIFACT_CACHE = {}


def _train_fallback_artifact():
    """Latih ulang artefak model harga wajar jika artefak .joblib tidak kompatibel versi."""
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    listings_df = pd.read_csv(DATA_DIR / "listings_clean.csv")
    market_df = pd.read_csv(DATA_DIR / "market_prices_clean.csv")

    market_ref = (
        market_df.groupby(["product", "area"], as_index=False)["ref_price_per_kg"]
        .mean()
    )
    market_ref["ref_price_per_kg"] = market_ref["ref_price_per_kg"].round(-2).astype(int)
    fallback_ref = int(round(market_df["ref_price_per_kg"].mean(), -2))

    train_df = listings_df.drop(columns=["ref_price_per_kg"], errors="ignore").merge(
        market_ref, on=["product", "area"], how="left"
    )
    train_df["ref_price_per_kg"] = train_df["ref_price_per_kg"].fillna(fallback_ref)
    train_df["grade_rank"] = train_df["grade"].astype(str).str.upper().map(GRADE_RANK).fillna(2)
    train_df["can_deliver_flag"] = (
        train_df["can_deliver"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin({"ya", "true", "1", "yes"})
        .astype(int)
    )

    cat_features = ["product", "grade", "area", "packaging"]
    num_features = ["quantity_kg", "grade_rank", "can_deliver_flag", "ref_price_per_kg"]
    X = train_df[cat_features + num_features]
    y = np.log(train_df["price_per_kg"].clip(lower=100))

    pipelines = {}
    for key, alpha in [("low", 0.1), ("mid", 0.5), ("high", 0.9)]:
        prep = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_features),
            ("num", StandardScaler(), num_features),
        ])
        reg = GradientBoostingRegressor(
            loss="quantile", alpha=alpha, n_estimators=150,
            learning_rate=0.06, max_depth=3, random_state=42,
        )
        pipelines[key] = Pipeline([("prep", prep), ("reg", reg)]).fit(X, y)

    mid_pipe = pipelines["mid"]
    feat_names = mid_pipe.named_steps["prep"].get_feature_names_out()
    importances = mid_pipe.named_steps["reg"].feature_importances_
    feature_importances = sorted(
        [{"feature": str(n), "importance": float(v)} for n, v in zip(feat_names, importances)],
        key=lambda d: d["importance"],
        reverse=True,
    )

    margin_by_product = {p: 2.0 for p in train_df["product"].unique()}
    return {
        "pipelines": pipelines,
        "use_log_target": True,
        "cat_features": cat_features,
        "num_features": num_features,
        "market_ref_table": market_ref,
        "negotiation_margin_by_product": margin_by_product,
        "fallback_ref_price": fallback_ref,
        "feature_importances": feature_importances,
    }


def _load_artifact(model_path=DEFAULT_MODEL_PATH):
    """Muat artefak model harga wajar, atau latih ulang di memori jika versi tidak cocok."""
    path = Path(model_path)
    cache_key = str(path.resolve())
    if cache_key in _ARTIFACT_CACHE:
        return _ARTIFACT_CACHE[cache_key]

    if path.exists():
        try:
            artifact = joblib.load(path)
            _ARTIFACT_CACHE[cache_key] = artifact
            return artifact
        except (TypeError, ValueError, AttributeError, ModuleNotFoundError) as exc:
            print(f"[ml_price] Artefak tidak kompatibel ({exc}); melatih ulang di memori...")
            artifact = _train_fallback_artifact()
            _ARTIFACT_CACHE[cache_key] = artifact
            return artifact

    raise FileNotFoundError(
        f"Artefak model belum ditemukan di {path}. Jalankan notebooks/ml_price.ipynb terlebih dahulu."
    )


def _lookup_ref_price(artifact, product, area):
    """Ambil rata-rata harga acuan pasar lokal untuk pasangan komoditas dan wilayah."""
    ref_table = artifact["market_ref_table"]
    matched = ref_table[(ref_table["product"] == product) & (ref_table["area"] == area)]
    if len(matched) > 0:
        return int(matched["ref_price_per_kg"].iloc[0])

    # Fallback ke rata-rata komoditas lintas wilayah jika pasangan tidak ditemukan
    prod_only = ref_table[ref_table["product"] == product]
    if len(prod_only) > 0:
        return int(round(prod_only["ref_price_per_kg"].mean(), -2))
    return int(artifact["fallback_ref_price"])


def _format_driver_label(raw_name):
    """Ubah nama fitur internal scikit-learn menjadi label bahasa Indonesia yang mudah dibaca."""
    cleaned = raw_name.replace("cat__", "").replace("num__", "")
    replacements = {
        "ref_price_per_kg": "Harga acuan pasar wilayah",
        "grade_rank": "Tingkat mutu (Grade)",
        "quantity_kg": "Volume panen (kg)",
        "can_deliver_flag": "Kesiapan armada antar",
        "product_": "Jenis komoditas: ",
        "grade_": "Grade: ",
        "area_": "Wilayah: ",
        "packaging_": "Kemasan: ",
    }
    for prefix, label in replacements.items():
        if cleaned.startswith(prefix):
            return cleaned.replace(prefix, label, 1)
    return cleaned


def predict_fair_price(farmer_input, model_path=DEFAULT_MODEL_PATH):
    """
    Prediksi rentang harga pasar wajar dan evaluasi posisi harga jual petani.

    Parameter:
    - farmer_input (dict): berisi kunci `product`, `quantity_kg`, `grade`,
      `price_per_kg`, `area`, `packaging`, dan `can_deliver`.

    Mengembalikan dict sesuai kontrak integrasi:
    - price_low (int): batas bawah harga wajar (Rp/kg)
    - price_mid (int): estimasi tengah harga wajar (Rp/kg)
    - price_high (int): batas atas harga wajar (Rp/kg)
    - status (str): "Di Bawah Pasar", "Kompetitif", atau "Terlalu Mahal"
    - diff_pct (float): selisih persentase harga petani terhadap price_mid
    - negotiation_margin_pct (float): rata-rata margin negosiasi historis (%)
    - recommended_opening_price (int): saran harga buka untuk ruang negosiasi (Rp/kg)
    - area_comparison (list[dict]): perbandingan harga acuan antar wilayah Jawa Timur
    - top_drivers (list[dict]): faktor pendorong utama harga (`feature`, `impact`)
    """
    artifact = _load_artifact(model_path)
    pipelines = artifact["pipelines"]

    product = str(farmer_input["product"]).strip()
    grade = str(farmer_input["grade"]).strip().upper()
    area = str(farmer_input["area"]).strip()
    packaging = str(farmer_input["packaging"]).strip()
    quantity_kg = int(farmer_input["quantity_kg"])
    farmer_price = int(farmer_input["price_per_kg"])
    can_deliver_flag = int(bool(farmer_input.get("can_deliver", False)))

    ref_price = _lookup_ref_price(artifact, product, area)

    row_df = pd.DataFrame([{
        "product": product,
        "grade": grade,
        "area": area,
        "packaging": packaging,
        "quantity_kg": quantity_kg,
        "grade_rank": GRADE_RANK.get(grade, 2),
        "can_deliver_flag": can_deliver_flag,
        "ref_price_per_kg": ref_price,
    }])

    # Pastikan urutan batas bawah <= tengah <= atas selalu konsisten
    use_log = artifact.get("use_log_target", False)
    raw_low = pipelines["low"].predict(row_df)[0]
    raw_mid = pipelines["mid"].predict(row_df)[0]
    raw_high = pipelines["high"].predict(row_df)[0]
    if use_log:
        raw_low, raw_mid, raw_high = np.exp(raw_low), np.exp(raw_mid), np.exp(raw_high)

    pred_low = int(round(raw_low, -2))
    pred_mid = int(round(raw_mid, -2))
    pred_high = int(round(raw_high, -2))
    price_low, price_mid, price_high = sorted([pred_low, pred_mid, pred_high])

    if farmer_price < price_low:
        status = "Di Bawah Pasar"
    elif farmer_price > price_high:
        status = "Terlalu Mahal"
    else:
        status = "Kompetitif"

    diff_pct = round(((farmer_price - price_mid) / max(1, price_mid)) * 100, 1)

    # Susun penjelasan spesifik untuk input petani + bobot faktor utama model
    ref_diff_pct = round(((farmer_price - ref_price) / max(1, ref_price)) * 100, 1)
    ref_sign = "+" if ref_diff_pct > 0 else ""
    grade_notes = {
        "A": "Grade A (mutu tertinggi, umumnya +10–12% di atas standar)",
        "B": "Grade B (mutu menengah, acuan standar pasar induk & UMKM)",
        "C": "Grade C (mutu ekonomis, biasanya -10–12% di bawah standar)",
    }

    tailored_drivers = [
        {
            "feature": f"Acuan pasar {area} untuk {product}: Rp {ref_price:,}/kg (harga Anda {ref_sign}{ref_diff_pct}%)",
            "impact": round(ref_diff_pct, 1),
        },
        {
            "feature": grade_notes.get(grade, f"Grade {grade}"),
            "impact": 12.0 if grade == "A" else (-12.0 if grade == "C" else 0.0),
        },
        {
            "feature": f"Kemasan '{packaging}' & volume {quantity_kg:,} kg ({'siap antar' if can_deliver_flag else 'ambil di desa'})",
            "impact": round(float(artifact["feature_importances"][0]["importance"]) * 100, 1),
        },
    ]

    # Hitung saran harga buka (margin negosiasi) & perbandingan harga antar wilayah
    margin_map = artifact.get("negotiation_margin_by_product", {})
    margin_pct = float(margin_map.get(product, 2.0))
    recommended_opening_price = int(round(price_mid * (1 + margin_pct / 100), -2))

    ref_table = artifact["market_ref_table"]
    area_comparison = (
        ref_table[ref_table["product"] == product]
        .sort_values("ref_price_per_kg", ascending=False)[["area", "ref_price_per_kg"]]
        .to_dict("records")
    )

    return {
        "price_low": price_low,
        "price_mid": price_mid,
        "price_high": price_high,
        "status": status,
        "diff_pct": diff_pct,
        "negotiation_margin_pct": margin_pct,
        "recommended_opening_price": recommended_opening_price,
        "area_comparison": area_comparison,
        "top_drivers": tailored_drivers,
    }


if __name__ == "__main__":
    contoh = {
        "product": "Cabai Merah Besar",
        "quantity_kg": 400,
        "grade": "B",
        "price_per_kg": 30000,
        "area": "Kediri",
        "packaging": "Keranjang Bambu Berventilasi",
        "can_deliver": False,
    }
    print(predict_fair_price(contoh))

