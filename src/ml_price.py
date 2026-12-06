"""
Modul inferensi ML Regresi Estimasi Harga Wajar untuk TaniLink.

Memuat artefak model kuantil (`models/ml_price.joblib`) yang dilatih di
`notebooks/ml_price.ipynb` dan menyediakan fungsi `predict_fair_price`
tanpa kode antarmuka Streamlit agar mudah diintegrasikan ke `app.py`.

Catatan: Seluruh prediksi berbasis data sintetis untuk demonstrasi.
"""

from pathlib import Path
import joblib
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH = ROOT_DIR / "models" / "ml_price.joblib"
GRADE_RANK = {"A": 3, "B": 2, "C": 1}


def _load_artifact(model_path=DEFAULT_MODEL_PATH):
    """Muat artefak model harga wajar yang sudah tersimpan."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Artefak model belum ditemukan di {path}. Jalankan notebooks/ml_price.ipynb terlebih dahulu."
        )
    return joblib.load(path)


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
    pred_low = int(round(pipelines["low"].predict(row_df)[0], -2))
    pred_mid = int(round(pipelines["mid"].predict(row_df)[0], -2))
    pred_high = int(round(pipelines["high"].predict(row_df)[0], -2))
    price_low, price_mid, price_high = sorted([pred_low, pred_mid, pred_high])

    if farmer_price < price_low:
        status = "Di Bawah Pasar"
    elif farmer_price > price_high:
        status = "Terlalu Mahal"
    else:
        status = "Kompetitif"

    diff_pct = round(((farmer_price - price_mid) / max(1, price_mid)) * 100, 1)

    top_drivers = [
        {
            "feature": _format_driver_label(item["feature"]),
            "impact": round(float(item["importance"]) * 100, 1),
        }
        for item in artifact["feature_importances"][:5]
    ]

    return {
        "price_low": price_low,
        "price_mid": price_mid,
        "price_high": price_high,
        "status": status,
        "diff_pct": diff_pct,
        "top_drivers": top_drivers,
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

