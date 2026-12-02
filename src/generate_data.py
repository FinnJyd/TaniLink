"""Generator dataset sintetis organik untuk prototipe TaniLink.

Menghasilkan 5 file CSV di `data/raw/` dengan random seed tetap (42)
dan aturan transparan. Data ini merupakan data sintetis untuk demonstrasi,
bukan data transaksi nyata, serta sengaja menyertakan variasi format dan
nilai kosong ringan untuk tahap preprocessing.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import random

import pandas as pd

SEED = 42
BASE_DATE = date(2026, 12, 1)
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# Jumlah entitas menggunakan bilangan prima agar distribusi organik
NUM_SUPPLIERS = 19
NUM_LISTINGS = 101
NUM_BUYER_REQUESTS = 43
NUM_INTERACTIONS = 307
# 5 komoditas x 3 grade (15) + 2 panduan umum = 17 dokumen

AREAS = [
    "Malang",
    "Kediri",
    "Blitar",
    "Probolinggo",
    "Nganjuk",
    "Banyuwangi",
    "Jember",
]

COMMODITIES: dict[str, dict] = {
    "Cabai Merah Besar": {
        "varieties": ["Gada MK", "Imola", "Lokal Batu"],
        "qty_range": (100, 900),
        "base_price": (24000, 36000),
        "packagings": ["Keranjang Bambu Berventilasi", "Kardus Berlubang", "Karung Jaring"],
    },
    "Bawang Merah": {
        "varieties": ["Bauji", "Tajuk", "Bima Brebes"],
        "qty_range": (150, 1200),
        "base_price": (22000, 33000),
        "packagings": ["Karung Jaring", "Keranjang Plastik", "Karung Goni"],
    },
    "Jagung Pipilan": {
        "varieties": ["NK Perkasa", "Bisi-18", "Pioner P27"],
        "qty_range": (500, 3500),
        "base_price": (4800, 6400),
        "packagings": ["Karung Plastik 50 kg", "Karung Goni", "Curah Pikap"],
    },
    "Gabah Kering Panen": {
        "varieties": ["IR-64", "Ciherang", "Inpari 32"],
        "qty_range": (500, 4500),
        "base_price": (5200, 6700),
        "packagings": ["Karung Plastik 50 kg", "Karung Goni", "Karung Jumbo"],
    },
    "Tomat": {
        "varieties": ["Servo", "Tymoti", "Permata"],
        "qty_range": (150, 1400),
        "base_price": (6000, 11500),
        "packagings": ["Peti Kayu", "Keranjang Plastik", "Kardus Berlubang"],
    },
}

GRADES = ["A", "B", "C"]
GRADE_RANK = {"A": 3, "B": 2, "C": 1}
GRADE_PRICE_MULT = {"A": 1.12, "B": 1.00, "C": 0.88}

SUPPLIER_PREFIXES = [
    "Kelompok Tani",
    "Gapoktan",
    "Koperasi Tani",
    "Paguyuban Petani",
]
SUPPLIER_NAMES_CORE = [
    "Sumber Makmur",
    "Tani Sejahtera",
    "Sari Bumi",
    "Harapan Jaya",
    "Maju Bersama",
    "Subur Lestari",
    "Karya Tani",
    "Bintang Timur",
    "Tirta Mulya",
    "Sido Dadi",
    "Lumbung Desa",
    "Mandiri Jaya",
    "Gemah Ripah",
    "Berkah Panen",
    "Tunas Hijau",
    "Mekar Sari",
    "Rukun Tani",
    "Cahaya Desa",
    "Padi Mas",
]

BUYER_TYPES = ["Pasar Induk", "UMKM Olahan", "Restoran/Katering", "Grosir"]
BUYER_NAME_MAP = {
    "Pasar Induk": ["Lapak Segar Gadang", "Kios Utama Pare", "Mitra Sayur Kepanjen", "Sentra Induk Rogojampi"],
    "UMKM Olahan": ["UMKM Sambal Nusantara", "Dapur Bawang Jaya", "Olahan Pangan Mandiri", "Pabrik Saus Timur"],
    "Restoran/Katering": ["Katering Sehat Malang", "Warung Nusantara", "Dapur Bersama Jember", "Resto Kuliner Jatim"],
    "Grosir": ["UD Hasil Bumi", "Grosir Pangan Kediri", "Distributor Tani Blitar", "CV Pangan Raya"],
}


def _messy_area(rng: random.Random, area: str) -> str:
    """Tambahkan variasi penulisan wilayah untuk menguji preprocessing."""
    roll = rng.random()
    if roll < 0.12:
        return f"Kab. {area}"
    if roll < 0.20:
        return area.lower()
    if roll < 0.26:
        return f" KAB. {area.upper()} "
    return area


def _messy_grade(rng: random.Random, grade: str) -> str:
    """Tambahkan variasi penulisan grade untuk menguji preprocessing."""
    roll = rng.random()
    if roll < 0.15:
        return f"Grade {grade}"
    if roll < 0.22:
        return f"grade {grade.lower()}"
    if roll < 0.26:
        return f" {grade} "
    return grade


def _messy_date(rng: random.Random, d: date) -> str:
    """Campurkan format tanggal ISO dan DD/MM/YYYY."""
    if rng.random() < 0.20:
        return d.strftime("%d/%m/%Y")
    return d.isoformat()


def generate_suppliers(rng: random.Random) -> pd.DataFrame:
    """Bangkitkan 19 data profil pemasok desa fiktif (tanpa PII nyata)."""
    rows = []
    access_options = [
        "Jalan desa beraspal, masuk pikap dan engkel",
        "Jalan makadam, bisa dilalui pikap L300",
        "Akses dekat jalan raya kecamatan, masuk truk kecil",
    ]
    payment_options = ["Tunai saat serah terima", "Transfer H+1", "Tunai / Transfer"]

    for i in range(1, NUM_SUPPLIERS + 1):
        area = AREAS[(i - 1) % len(AREAS)]
        prefix = SUPPLIER_PREFIXES[(i - 1) % len(SUPPLIER_PREFIXES)]
        name = f"{prefix} {SUPPLIER_NAMES_CORE[i - 1]}"
        can_deliver = rng.random() < 0.55
        access = rng.choice(access_options)
        payment = rng.choice(payment_options)
        note = (
            f"Pemasok berbasis di {area}. {access}. "
            f"{'Menyediakan antar ke area sekitar.' if can_deliver else 'Barang diambil di titik kumpul desa.'} "
            f"Pembayaran: {payment}."
        )
        if rng.random() < 0.2:
            note = f"  {note}  "

        rows.append(
            {
                "supplier_id": f"SUP-{i:02d}",
                "supplier_name": name,
                "area": _messy_area(rng, area),
                "village_access": access,
                "can_deliver": "Ya" if can_deliver else "Tidak",
                "payment_terms": payment,
                "profile_notes": note,
            }
        )
    return pd.DataFrame(rows)


def generate_listings(rng: random.Random, suppliers_df: pd.DataFrame) -> pd.DataFrame:
    """Bangkitkan 101 listing hasil panen dari pemasok sintetis."""
    rows = []
    commodity_names = list(COMMODITIES.keys())

    for i in range(1, NUM_LISTINGS + 1):
        sup_row = suppliers_df.iloc[rng.randrange(len(suppliers_df))]
        product = commodity_names[(i - 1) % len(commodity_names)]
        spec = COMMODITIES[product]

        variety = rng.choice(spec["varieties"])
        grade = rng.choices(GRADES, weights=[0.35, 0.45, 0.20])[0]
        qty = rng.randrange(spec["qty_range"][0], spec["qty_range"][1] + 1, 50)
        min_order = max(50, int(qty * rng.choice([0.2, 0.3, 0.5])))
        base_p = rng.randint(spec["base_price"][0], spec["base_price"][1])
        price = int(round((base_p * GRADE_PRICE_MULT[grade]) / 100.0) * 100)
        avail_date = BASE_DATE + timedelta(days=rng.randint(0, 14))
        packaging = rng.choice(spec["packagings"])

        clean_area = sup_row["area"].strip().replace("KAB. ", "").replace("Kab. ", "").title()
        desc = (
            f"Panen {product} varietas {variety} di {clean_area}. "
            f"Mutu Grade {grade}, stok {qty} kg, dikemas menggunakan {packaging}. "
            f"Siap panen mulai {avail_date.isoformat()}."
        )
        if rng.random() < 0.2:
            desc = f" {desc}  "

        rows.append(
            {
                "listing_id": f"LST-{i:03d}",
                "supplier_id": sup_row["supplier_id"],
                "product": product,
                "variety": variety,
                "quantity_kg": qty,
                "min_order_kg": None if rng.random() < 0.10 else min_order,
                "grade": _messy_grade(rng, grade),
                "price_per_kg": price,
                "available_date": _messy_date(rng, avail_date),
                "packaging": None if rng.random() < 0.08 else packaging,
                "description": desc,
            }
        )
    return pd.DataFrame(rows)


def generate_buyer_requests(rng: random.Random) -> pd.DataFrame:
    """Bangkitkan 43 permintaan kebutuhan buyer sintetis."""
    rows = []
    commodity_names = list(COMMODITIES.keys())

    for i in range(1, NUM_BUYER_REQUESTS + 1):
        buyer_type = BUYER_TYPES[(i - 1) % len(BUYER_TYPES)]
        buyer_name = rng.choice(BUYER_NAME_MAP[buyer_type])
        product = commodity_names[(i - 1) % len(commodity_names)]
        spec = COMMODITIES[product]
        target_area = AREAS[rng.randrange(len(AREAS))]

        if buyer_type == "Pasar Induk":
            min_grade = rng.choice(["B", "C"])
            needed_kg = rng.randrange(400, min(spec["qty_range"][1], 2500) + 1, 50)
            price_factor = rng.uniform(0.92, 1.04)
            delivery_req = rng.random() < 0.45
        elif buyer_type == "UMKM Olahan":
            min_grade = rng.choice(["A", "B"])
            needed_kg = rng.randrange(150, min(spec["qty_range"][1], 1200) + 1, 50)
            price_factor = rng.uniform(1.00, 1.15)
            delivery_req = rng.random() < 0.65
        elif buyer_type == "Restoran/Katering":
            min_grade = "A"
            needed_kg = rng.randrange(100, min(spec["qty_range"][1], 600) + 1, 50)
            price_factor = rng.uniform(1.05, 1.20)
            delivery_req = rng.random() < 0.80
        else:  # Grosir
            min_grade = rng.choice(["A", "B"])
            needed_kg = rng.randrange(500, spec["qty_range"][1] + 1, 50)
            price_factor = rng.uniform(0.95, 1.08)
            delivery_req = rng.random() < 0.35

        mid_price = (spec["base_price"][0] + spec["base_price"][1]) / 2
        max_price = int(round((mid_price * price_factor) / 100.0) * 100)
        needed_date = BASE_DATE + timedelta(days=rng.randint(2, 16))

        note = (
            f"{buyer_name} ({buyer_type}) mencari {product} minimal Grade {min_grade} "
            f"sekitar {needed_kg} kg untuk area {target_area}. "
            f"{'Wajib antar ke gudang buyer.' if delivery_req else 'Bisa jemput jika volume sesuai.'}"
        )

        rows.append(
            {
                "request_id": f"REQ-{i:03d}",
                "buyer_name": buyer_name,
                "buyer_type": buyer_type,
                "target_area": _messy_area(rng, target_area),
                "product": product,
                "needed_kg": needed_kg,
                "min_grade": _messy_grade(rng, min_grade),
                "max_price_per_kg": max_price,
                "needed_date": _messy_date(rng, needed_date),
                "delivery_required": "Ya" if delivery_req else "Tidak",
                "notes": None if rng.random() < 0.08 else note,
            }
        )
    return pd.DataFrame(rows)


def _clean_grade_val(val: str) -> str:
    return val.strip().upper().replace("GRADE ", "")


def _clean_area_val(val: str) -> str:
    return val.strip().replace("KAB. ", "").replace("Kab. ", "").title()


def _parse_date_val(val: str) -> date:
    if "/" in val:
        d, m, y = val.split("/")
        return date(int(y), int(m), int(d))
    return date.fromisoformat(val)


def generate_interactions(
    rng: random.Random,
    suppliers_df: pd.DataFrame,
    listings_df: pd.DataFrame,
    requests_df: pd.DataFrame,
) -> pd.DataFrame:
    """Bangkitkan 307 riwayat interaksi transaksi untuk melatih ML dan konteks RAG."""
    sup_lookup = suppliers_df.set_index("supplier_id").to_dict("index")
    rows = []

    for i in range(1, NUM_INTERACTIONS + 1):
        req = requests_df.iloc[(i - 1) % len(requests_df)]
        same_prod = listings_df[listings_df["product"] == req["product"]]
        if len(same_prod) > 0 and rng.random() < 0.90:
            lst = same_prod.iloc[rng.randrange(len(same_prod))]
        else:
            lst = listings_df.iloc[rng.randrange(len(listings_df))]

        sup = sup_lookup[lst["supplier_id"]]
        lst_grade = _clean_grade_val(str(lst["grade"]))
        req_grade = _clean_grade_val(str(req["min_grade"]))
        lst_area = _clean_area_val(str(sup["area"]))
        req_area = _clean_area_val(str(req["target_area"]))
        lst_date = _parse_date_val(str(lst["available_date"]))
        req_date = _parse_date_val(str(req["needed_date"]))

        # Hitung skor probabilistik transparan berdasarkan perilaku tipe buyer
        score = 0.0
        reasons_pos = []
        reasons_neg = []

        if lst["product"] == req["product"]:
            score += 2.0
        else:
            score -= 4.0
            reasons_neg.append("komoditas tidak sesuai")

        if lst["quantity_kg"] >= req["needed_kg"]:
            score += 1.2
            reasons_pos.append("stok mencukupi")
        else:
            score -= 1.0
            reasons_neg.append("volume belum memenuhi kebutuhan")

        grade_diff = GRADE_RANK[lst_grade] - GRADE_RANK[req_grade]
        if grade_diff >= 0:
            score += 1.1
            reasons_pos.append("grade memenuhi standar")
        else:
            penalty = 1.6 if req["buyer_type"] in ("UMKM Olahan", "Restoran/Katering") else 0.7
            score -= penalty
            reasons_neg.append("grade di bawah permintaan")

        price_ratio = lst["price_per_kg"] / max(1, req["max_price_per_kg"])
        if price_ratio <= 1.0:
            score += 1.3
            reasons_pos.append("harga masuk anggaran")
        elif price_ratio <= 1.08:
            score -= 0.4 if req["buyer_type"] in ("UMKM Olahan", "Restoran/Katering") else 1.2
            reasons_neg.append("harga sedikit di atas anggaran")
        else:
            score -= 2.0
            reasons_neg.append("harga terlalu tinggi")

        if lst_area == req_area:
            score += 0.7
            reasons_pos.append("wilayah sama")

        if req["delivery_required"] == "Ya" and sup["can_deliver"] == "Tidak":
            score -= 1.1
            reasons_neg.append("pemasok tidak menyediakan antar")

        day_diff = (lst_date - req_date).days
        if day_diff <= 1:
            score += 0.6
        else:
            score -= 0.9
            reasons_neg.append("tanggal panen terlambat")

        # Interaksi kemasan khusus komoditas rentan (Cabai/Tomat) pada UMKM/Resto
        pkg = str(lst["packaging"] or "")
        if lst["product"] in ("Cabai Merah Besar", "Tomat") and "Keranjang" in pkg:
            score += 0.5
            reasons_pos.append("kemasan berventilasi aman")
        elif lst["product"] in ("Cabai Merah Besar", "Tomat") and "Karung" in pkg:
            score -= 0.6
            reasons_neg.append("kemasan karung berisiko lembap")

        # Tambah variasi acak realistis
        score += rng.gauss(0, 0.55)
        matched = 1 if score >= 2.2 else 0

        if matched == 1:
            outcome = "deal_selesai"
            note = f"Transaksi berhasil: {', '.join(reasons_pos[:2]) or 'kesepakatan harga dan mutu tercapai'}."
        else:
            if "harga" in " ".join(reasons_neg):
                outcome = "tidak_cocok_harga"
            elif "grade" in " ".join(reasons_neg) or "kemasan" in " ".join(reasons_neg):
                outcome = "ditolak_mutu"
            elif "antar" in " ".join(reasons_neg) or "terlambat" in " ".join(reasons_neg):
                outcome = "batal_logistik"
            else:
                outcome = "negosiasi_gagal"
            note = f"Belum deal ({outcome}): {', '.join(reasons_neg[:2]) or 'ketidakcocokan jadwal'}."

        rows.append(
            {
                "interaction_id": f"INT-{i:03d}",
                "request_id": req["request_id"],
                "listing_id": lst["listing_id"],
                "matched": matched,
                "outcome_status": outcome,
                "feedback_note": None if rng.random() < 0.12 else note,
            }
        )
    return pd.DataFrame(rows)


def generate_commodity_guides() -> pd.DataFrame:
    """Bangkitkan 17 panduan mutu grade & logistik desa untuk rujukan RAG."""
    rows = []
    guide_idx = 1

    grade_desc = {
        "A": ("Ukuran seragam, segar, bebas busuk/hama (<2%).", "Gunakan kemasan berventilasi atau karung kering bersih, pisahkan dari hasil sortir bawah."),
        "B": ("Ukuran cukup seragam, cacat fisik ringan maksimal 8%.", "Cocok untuk pasar induk dan olahan; pastikan tidak tercampur daun/kotoran."),
        "C": ("Ukuran campuran, perlu sortir ulang di tingkat pembeli.", "Tawarkan harga lebih kompetitif atau fokus untuk olahan cepat."),
    }

    for product in COMMODITIES:
        for grade in GRADES:
            std, handling = grade_desc[grade]
            rows.append(
                {
                    "guide_id": f"GUIDE-{guide_idx:03d}",
                    "product": product,
                    "grade": grade,
                    "quality_standard": f"Standar {product} Grade {grade}: {std}",
                    "handling_note": f"Penanganan {product} Grade {grade}: {handling}",
                }
            )
            guide_idx += 1

    # Tambah 2 panduan umum agar total 17 dokumen (bilangan prima)
    general_guides = [
        (
            "Umum",
            "Semua",
            "Transparansi spesifikasi panen (grade jujur, perkiraan susut, dan foto/kondisi riil) meningkatkan peluang buyer langsung menerima barang tanpa perantara.",
            "Untuk komoditas basah (Cabai dan Tomat), hindari karung plastik tertutup rapat saat pengiriman jarak jauh antar kabupaten.",
        ),
        (
            "Umum",
            "Semua",
            "Koordinasi pengumpulan dan transportasi desa dapat menggabungkan muatan 2-3 petani agar memenuhi minimal muatan pikap sehingga biaya kirim per kg lebih murah.",
            "Sepakati metode pembayaran (tunai saat serah terima atau transfer H+1) sebelum armada berangkat dari desa.",
        ),
    ]
    for prod, grd, std, handling in general_guides:
        rows.append(
            {
                "guide_id": f"GUIDE-{guide_idx:03d}",
                "product": prod,
                "grade": grd,
                "quality_standard": std,
                "handling_note": handling,
            }
        )
        guide_idx += 1

    return pd.DataFrame(rows)


def main() -> None:
    """Jalankan seluruh generator dan simpan CSV ke data/raw/."""
    rng = random.Random(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    suppliers_df = generate_suppliers(rng)
    listings_df = generate_listings(rng, suppliers_df)
    requests_df = generate_buyer_requests(rng)
    interactions_df = generate_interactions(rng, suppliers_df, listings_df, requests_df)
    guides_df = generate_commodity_guides()

    suppliers_df.to_csv(RAW_DIR / "suppliers.csv", index=False)
    listings_df.to_csv(RAW_DIR / "listings.csv", index=False)
    requests_df.to_csv(RAW_DIR / "buyer_requests.csv", index=False)
    interactions_df.to_csv(RAW_DIR / "interactions.csv", index=False)
    guides_df.to_csv(RAW_DIR / "commodity_guides.csv", index=False)

    print("Data sintetis untuk demonstrasi (bukan data transaksi nyata) berhasil dibuat:")
    print(f"- suppliers.csv       : {len(suppliers_df)} baris")
    print(f"- listings.csv        : {len(listings_df)} baris")
    print(f"- buyer_requests.csv  : {len(requests_df)} baris")
    print(f"- interactions.csv    : {len(interactions_df)} baris")
    print(f"- commodity_guides.csv: {len(guides_df)} baris")


if __name__ == "__main__":
    main()

