"""
Generator dataset sintetis TaniLink (data/raw/*.csv).
Catatan: Data sintetis untuk demonstrasi, bukan data transaksi nyata.
"""

from datetime import date, timedelta
from pathlib import Path
import math
import random
import pandas as pd

SEED = 42
BASE_DATE = date(2026, 12, 1)
RAW_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "raw"

# Jumlah entitas bersih 
NUM_GUIDES = 223
NUM_BUYERS = 151
NUM_SUPPLIERS = 163
NUM_ROUTES = 127
NUM_MARKET_PRICES = 521
NUM_BUYER_REQUESTS = 733
NUM_LISTINGS = 1699
NUM_INTERACTIONS = 4799

# 11 wilayah sentra pertanian Jawa Timur + koordinat perkiraan (lat, lon)
AREA_COORDS = {
    "Malang": (-7.98, 112.63),
    "Kediri": (-7.82, 112.01),
    "Blitar": (-8.10, 112.17),
    "Probolinggo": (-7.75, 113.21),
    "Nganjuk": (-7.60, 111.90),
    "Banyuwangi": (-8.22, 114.37),
    "Jember": (-8.17, 113.70),
    "Batu": (-7.87, 112.52),
    "Lumajang": (-8.13, 113.22),
    "Pasuruan": (-7.65, 112.90),
    "Tuban": (-6.90, 112.05),
}
AREAS = list(AREA_COORDS.keys())
AREA_WEIGHTS = [14, 13, 10, 8, 11, 9, 12, 4, 6, 8, 5]

# Spesialisasi komoditas tiap wilayah (12 komoditas:
# Cabai, Bawang, Jagung, Gabah, Tomat, Kentang, Kedelai, Mangga, Pisang, Kopi, Jahe, Kunyit)
AREA_COMMODITY_WEIGHTS = {
    "Malang":      [0.14, 0.08, 0.08, 0.08, 0.14, 0.10, 0.05, 0.06, 0.09, 0.10, 0.05, 0.03],
    "Kediri":      [0.09, 0.09, 0.15, 0.15, 0.06, 0.04, 0.09, 0.06, 0.05, 0.04, 0.09, 0.09],
    "Blitar":      [0.08, 0.07, 0.15, 0.15, 0.07, 0.04, 0.08, 0.05, 0.06, 0.06, 0.10, 0.09],
    "Probolinggo": [0.08, 0.18, 0.10, 0.10, 0.06, 0.10, 0.05, 0.18, 0.05, 0.04, 0.03, 0.03],
    "Nganjuk":     [0.08, 0.20, 0.10, 0.12, 0.04, 0.04, 0.12, 0.05, 0.04, 0.03, 0.08, 0.10],
    "Banyuwangi":  [0.10, 0.07, 0.10, 0.16, 0.06, 0.04, 0.09, 0.06, 0.12, 0.12, 0.04, 0.04],
    "Jember":      [0.09, 0.07, 0.13, 0.15, 0.05, 0.04, 0.11, 0.05, 0.08, 0.15, 0.04, 0.04],
    "Batu":        [0.16, 0.08, 0.03, 0.03, 0.22, 0.22, 0.03, 0.05, 0.06, 0.04, 0.05, 0.03],
    "Lumajang":    [0.09, 0.07, 0.12, 0.13, 0.06, 0.06, 0.08, 0.05, 0.18, 0.08, 0.04, 0.04],
    "Pasuruan":    [0.10, 0.08, 0.11, 0.12, 0.08, 0.06, 0.06, 0.17, 0.06, 0.08, 0.04, 0.04],
    "Tuban":       [0.06, 0.07, 0.20, 0.18, 0.04, 0.03, 0.16, 0.08, 0.05, 0.03, 0.05, 0.05],
}

BUYER_TYPE_WEIGHTS = [0.34, 0.24, 0.14, 0.28]
BUYER_TYPE_COMMODITY_WEIGHTS = {
    "Pasar Induk":       [0.12, 0.12, 0.10, 0.10, 0.10, 0.10, 0.08, 0.09, 0.09, 0.02, 0.04, 0.04],
    "UMKM Olahan":       [0.16, 0.13, 0.06, 0.04, 0.10, 0.08, 0.09, 0.06, 0.06, 0.06, 0.08, 0.08],
    "Restoran/Katering": [0.18, 0.15, 0.02, 0.02, 0.16, 0.14, 0.03, 0.10, 0.10, 0.04, 0.03, 0.03],
    "Grosir":            [0.07, 0.08, 0.15, 0.15, 0.05, 0.07, 0.12, 0.07, 0.07, 0.09, 0.04, 0.04],
}

COMMODITIES = {
    "Cabai Merah Besar": {
        "varieties": ["Gada MK", "Imola", "Lokal Batu"],
        "aliases": ["Cabe Merah Besar", "Cabai Merah", "cabai merah besar"],
        "qty_range": (100, 950),
        "base_price": (24000, 36000),
        "packagings": ["Keranjang Bambu Berventilasi", "Kardus Berlubang", "Karung Jaring"],
        "perishable": True,
    },
    "Bawang Merah": {
        "varieties": ["Bauji", "Tajuk", "Bima Brebes"],
        "aliases": ["Bawang", "bawang merah", "Brambang Merah"],
        "qty_range": (150, 1300),
        "base_price": (22000, 33000),
        "packagings": ["Karung Jaring", "Keranjang Plastik", "Karung Goni"],
        "perishable": False,
    },
    "Jagung Pipilan": {
        "varieties": ["NK Perkasa", "Bisi-18", "Pioner P27"],
        "aliases": ["Jagung", "jagung pipil", "Jagung Kering"],
        "qty_range": (500, 3800),
        "base_price": (4800, 6400),
        "packagings": ["Karung Plastik 50 kg", "Karung Goni", "Curah Pikap"],
        "perishable": False,
    },
    "Gabah Kering Panen": {
        "varieties": ["IR-64", "Ciherang", "Inpari 32"],
        "aliases": ["Gabah", "GKP", "gabah kering panen"],
        "qty_range": (500, 4800),
        "base_price": (5200, 6700),
        "packagings": ["Karung Plastik 50 kg", "Karung Goni", "Karung Jumbo"],
        "perishable": False,
    },
    "Tomat": {
        "varieties": ["Servo", "Tymoti", "Permata"],
        "aliases": ["Tomat Sayur", "tomat merah", "Tomat Segar"],
        "qty_range": (150, 1500),
        "base_price": (6000, 11500),
        "packagings": ["Peti Kayu", "Keranjang Plastik", "Kardus Berlubang"],
        "perishable": True,
    },
    "Kentang": {
        "varieties": ["Granola", "Atlantik", "Tenggo"],
        "aliases": ["Kentang Sayur", "kentang granola", "Kentang Dieng"],
        "qty_range": (250, 2200),
        "base_price": (11000, 16500),
        "packagings": ["Karung Jaring", "Karung Goni", "Kardus Berlubang"],
        "perishable": True,
    },
    "Kedelai": {
        "varieties": ["Anjasmoro", "Grobogan", "Argomulyo"],
        "aliases": ["Kedelai Kering", "kedelai lokal", "Kacang Kedelai"],
        "qty_range": (400, 3200),
        "base_price": (9200, 12800),
        "packagings": ["Karung Plastik 50 kg", "Karung Goni", "Karung Jumbo"],
        "perishable": False,
    },
    "Mangga Arumanis": {
        "varieties": ["Arumanis 143", "Gadung Klonal", "Manalagi"],
        "aliases": ["Mangga", "mangga arumanis", "Mangga Gadung"],
        "qty_range": (200, 1800),
        "base_price": (13000, 22000),
        "packagings": ["Peti Kayu", "Kardus Berlubang", "Keranjang Plastik"],
        "perishable": True,
    },
    "Pisang Cavendish": {
        "varieties": ["Cavendish Sunpride", "Pisang Ambon", "Pisang Raja"],
        "aliases": ["Pisang", "pisang cavendish", "Pisang Segar"],
        "qty_range": (250, 2000),
        "base_price": (8500, 14500),
        "packagings": ["Kardus Berlubang", "Keranjang Plastik", "Curah Pikap"],
        "perishable": True,
    },
    "Kopi Robusta": {
        "varieties": ["Robusta Dampit", "Robusta Ijen", "Robusta Argopuro"],
        "aliases": ["Kopi", "kopi robusta", "Biji Kopi"],
        "qty_range": (150, 1500),
        "base_price": (42000, 62000),
        "packagings": ["Karung Goni", "Karung Plastik 50 kg", "Karung Jumbo"],
        "perishable": False,
    },
    "Jahe Merah": {
        "varieties": ["Jahe Merah Lokal", "Jahe Emprit", "Jahe Gajah"],
        "aliases": ["Jahe", "jahe merah", "Rimpang Jahe"],
        "qty_range": (100, 1100),
        "base_price": (24000, 36000),
        "packagings": ["Karung Jaring", "Keranjang Bambu Berventilasi", "Karung Goni"],
        "perishable": False,
    },
    "Kunyit": {
        "varieties": ["Kunyit Kuning", "Kunyit Putih", "Kunyit Lokal"],
        "aliases": ["Kunyit Segar", "kunyit", "Kunyir"],
        "qty_range": (150, 1400),
        "base_price": (9000, 15000),
        "packagings": ["Karung Jaring", "Karung Goni", "Keranjang Plastik"],
        "perishable": False,
    },
}

PACKAGING_ALIASES = {
    "Keranjang Bambu Berventilasi": ["krj bambu", "Keranjang Bambu"],
    "Keranjang Plastik": ["krj plastik", "Keranjang"],
    "Kardus Berlubang": ["kardus", "Kardus Ventilasi"],
    "Karung Jaring": ["krg jaring", "Karung Waring"],
    "Karung Plastik 50 kg": ["karung plastik", "Karung 50kg"],
    "Karung Goni": ["goni", "Karung Goni"],
    "Karung Jumbo": ["jumbo bag", "Karung Besar"],
    "Peti Kayu": ["peti", "Peti Kayu"],
    "Curah Pikap": ["curah", "Curah Bak"],
}

GRADES = ["A", "B", "C"]
GRADE_RANK = {"A": 3, "B": 2, "C": 1}
GRADE_PRICE_MULT = {"A": 1.12, "B": 1.00, "C": 0.88}

SUPPLIER_PREFIXES = ["Kelompok Tani", "Gapoktan", "Koperasi Tani", "Paguyuban Petani"]
SUPPLIER_CORES = [
    "Sumber Makmur", "Tani Sejahtera", "Sari Bumi", "Harapan Jaya", "Maju Bersama",
    "Subur Lestari", "Karya Tani", "Bintang Timur", "Tirta Mulya", "Sido Dadi",
    "Lumbung Desa", "Mandiri Jaya", "Gemah Ripah", "Berkah Panen", "Tunas Hijau",
]
VILLAGE_SUFFIXES = ["Rejo", "Asri", "Mulya", "Sari", "Agung", "Jaya", "Utama", "Baru"]

BUYER_TYPES = ["Pasar Induk", "UMKM Olahan", "Restoran/Katering", "Grosir"]
BUYER_PREFIXES = {
    "Pasar Induk": ["Lapak Segar", "Kios Utama", "Mitra Sayur", "Sentra Induk"],
    "UMKM Olahan": ["UMKM Olahan", "Dapur Pangan", "Pabrik Sambal", "Sentra Kripik"],
    "Restoran/Katering": ["Katering Sehat", "Warung Nusantara", "Dapur Kuliner", "Resto Sari"],
    "Grosir": ["UD Hasil Bumi", "Grosir Pangan", "Distributor Tani", "CV Pangan Raya"],
}


def haversine_km(c1, c2):
    """Hitung estimasi jarak darat (km) antar dua titik wilayah Jatim."""
    if c1 == c2:
        return 12
    lat1, lon1 = map(math.radians, c1)
    lat2, lon2 = map(math.radians, c2)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return int(round(2 * 6371.0 * math.asin(math.sqrt(a)) * 1.25))


def messy_area(rng, area):
    r = rng.random()
    if r < 0.12:
        return f"Kab. {area}"
    if r < 0.20:
        return area.lower()
    if r < 0.26:
        return f" KAB. {area.upper()} "
    return area


def messy_grade(rng, grade):
    r = rng.random()
    if r < 0.15:
        return f"Grade {grade}"
    if r < 0.22:
        return f"grade {grade.lower()}"
    if r < 0.26:
        return f" {grade} "
    return grade


def messy_date(rng, d):
    r = rng.random()
    if r < 0.18:
        return d.strftime("%d/%m/%Y")
    if r < 0.30:
        return d.strftime("%d-%b-%Y")
    return d.isoformat()


def messy_typo(rng, text):
    """Suntikkan salah ketik ringan (hilang 1 huruf) ~5% untuk menguji fuzzy matching."""
    if rng.random() >= 0.05 or len(text) < 6:
        return text
    idx = rng.randrange(1, len(text) - 1)
    if text[idx] == " ":
        return text
    return text[:idx] + text[idx + 1:]


def messy_qty(rng, qty_kg):
    r = rng.random()
    if r < 0.09:
        return f"{qty_kg / 1000:.2f} ton"
    if r < 0.16:
        return f"{qty_kg / 100:.1f} kuintal"
    if r < 0.25:
        return f"{qty_kg} kg"
    return qty_kg


def messy_price(rng, price):
    r = rng.random()
    if r < 0.08:
        return f"Rp {price:,}".replace(",", ".")
    if r < 0.14:
        return f"{price / 1000:.1f}rb"
    return price


def inject_duplicates(rng, df, frac=0.04):
    """Tambah sekitar 4% baris duplikat untuk latihan deduplikasi di preprocessing."""
    n_dups = max(1, int(len(df) * frac))
    idx = [rng.randrange(len(df)) for _ in range(n_dups)]
    return pd.concat([df, df.iloc[idx].copy()], ignore_index=True)


# Langkah 1: Data pemasok desa (113 pemasok unik, tanpa PII)
def build_suppliers(rng):
    clean_rows, raw_rows = [], []
    access_opts = [
        "Jalan desa beraspal, masuk pikap dan engkel",
        "Jalan makadam, bisa dilalui pikap L300",
        "Akses dekat jalan raya kecamatan, masuk truk kecil",
    ]
    for i in range(1, NUM_SUPPLIERS + 1):
        sup_id = f"SUP-{i:03d}"
        area = rng.choices(AREAS, weights=AREA_WEIGHTS)[0]
        name = (
            f"{SUPPLIER_PREFIXES[(i - 1) % len(SUPPLIER_PREFIXES)]} "
            f"{SUPPLIER_CORES[(i - 1) % len(SUPPLIER_CORES)]} "
            f"{VILLAGE_SUFFIXES[(i - 1) % len(VILLAGE_SUFFIXES)]} {i}"
        )
        can_deliver = rng.random() < 0.55
        cold_storage = rng.random() < 0.25
        years_active = rng.randint(1, 15)
        avg_rating = round(rng.uniform(3.6, 5.0), 2)
        weekly_cap = rng.randrange(800, 6000, 200)
        pref_pay_days = rng.choice([0, 1, 3, 7])
        access = rng.choice(access_opts)

        pay_label = "Tunai saat serah terima" if pref_pay_days == 0 else f"Maksimal tempo {pref_pay_days} hari"
        note = (
            f"Pemasok berbasis di {area} ({years_active} tahun aktif, rating {avg_rating}). "
            f"{access}. {'Menyediakan armada antar.' if can_deliver else 'Diambil di titik kumpul desa.'} "
            f"{'Memiliki gudang dingin.' if cold_storage else 'Penyimpanan suhu ruang.'} Preferensi bayar: {pay_label}."
        )

        row = {
            "supplier_id": sup_id,
            "supplier_name": name,
            "area": area,
            "village_access": access,
            "can_deliver": "Ya" if can_deliver else "Tidak",
            "has_cold_storage": "Ya" if cold_storage else "Tidak",
            "years_active": years_active,
            "avg_rating": avg_rating,
            "weekly_capacity_kg": weekly_cap,
            "preferred_payment_days": pref_pay_days,
            "profile_notes": note,
        }
        clean_rows.append(row)

        raw_row = dict(row)
        raw_row["supplier_name"] = f"  {name} " if rng.random() < 0.15 else name
        raw_row["area"] = messy_area(rng, area)
        raw_row["profile_notes"] = None if rng.random() < 0.05 else (f" {note}  " if rng.random() < 0.2 else note)
        raw_rows.append(raw_row)

    return pd.DataFrame(clean_rows), inject_duplicates(rng, pd.DataFrame(raw_rows))


# Langkah 2: Data buyer berulang (107 buyer)
def build_buyers(rng):
    clean_rows, raw_rows = [], []
    for i in range(1, NUM_BUYERS + 1):
        buyer_id = f"BUY-{i:03d}"
        b_type = rng.choices(BUYER_TYPES, weights=BUYER_TYPE_WEIGHTS)[0]
        base_area = rng.choices(AREAS, weights=AREA_WEIGHTS)[0]
        prefix = BUYER_PREFIXES[b_type][(i - 1) % len(BUYER_PREFIXES[b_type])]
        buyer_name = f"{prefix} {base_area} #{(i - 1) // len(AREAS) + 1}"

        if b_type == "Pasar Induk":
            pay_days = rng.choice([0, 1, 3])
            strictness = rng.choice(["Rendah", "Sedang"])
        elif b_type == "UMKM Olahan":
            pay_days = rng.choice([1, 3, 7])
            strictness = rng.choice(["Sedang", "Tinggi"])
        elif b_type == "Restoran/Katering":
            pay_days = rng.choice([3, 7, 14])
            strictness = "Tinggi"
        else:
            pay_days = rng.choice([0, 3, 7])
            strictness = rng.choice(["Sedang", "Tinggi"])

        note = (
            f"{buyer_name} ({b_type}) di {base_area}. Termin pembayaran: "
            f"{'Tunai' if pay_days == 0 else f'Tempo {pay_days} hari'}. Ketatnya sortir mutu: {strictness}."
        )
        row = {
            "buyer_id": buyer_id,
            "buyer_name": buyer_name,
            "buyer_type": b_type,
            "base_area": base_area,
            "payment_term_days": pay_days,
            "quality_strictness": strictness,
            "buyer_notes": note,
        }
        clean_rows.append(row)

        raw_row = dict(row)
        raw_row["base_area"] = messy_area(rng, base_area)
        raw_row["buyer_notes"] = None if rng.random() < 0.06 else note
        raw_rows.append(raw_row)

    return pd.DataFrame(clean_rows), inject_duplicates(rng, pd.DataFrame(raw_rows))


# Langkah 3: Data rute logistik antar 11 wilayah (127 rute)
def build_logistics_routes():
    rows, idx = [], 1
    for origin in AREAS:
        for dest in AREAS:
            dist = haversine_km(AREA_COORDS[origin], AREA_COORDS[dest])
            cost = int(round((150 + dist * 6.5) / 50.0) * 50)
            note = (
                "Pengumpulan lokal dalam kabupaten menggunakan pikap desa."
                if origin == dest
                else f"Rute antar kabupaten {origin} ke {dest} (~{dist} km), estimasi biaya Rp {cost}/kg."
            )
            rows.append({
                "route_id": f"RTE-{idx:03d}",
                "origin_area": origin,
                "dest_area": dest,
                "route_type": "Lokal" if origin == dest else "Reguler",
                "distance_km": dist,
                "est_transport_cost_per_kg": cost,
                "road_note": note,
            })
            idx += 1

    special_corridors = [
        ("Malang", "Pasuruan", "Koridor Tol Pandaan-Malang", 52, 450, "Akses tol mempercepat kirim komoditas segar."),
        ("Kediri", "Nganjuk", "Koridor Hub Wilis", 35, 350, "Jalur cepat sentra bawang merah."),
        ("Batu", "Malang", "Koridor Dataran Tinggi", 22, 300, "Rute pegunungan, disarankan keranjang berventilasi."),
        ("Probolinggo", "Lumajang", "Koridor Timur Selatan", 48, 450, "Jalur utama angkutan pikap & engkel."),
        ("Banyuwangi", "Jember", "Koridor Tapal Kuda", 102, 800, "Pengiriman malam hari disarankan untuk produk basah."),
        ("Blitar", "Kediri", "Koridor Selatan", 44, 400, "Akses jalan provinsi mulus untuk truk sedang."),
    ]
    for origin, dest, rtype, dist, cost, rnote in special_corridors:
        rows.append({
            "route_id": f"RTE-{idx:03d}",
            "origin_area": origin,
            "dest_area": dest,
            "route_type": rtype,
            "distance_km": dist,
            "est_transport_cost_per_kg": cost,
            "road_note": rnote,
        })
        idx += 1
    return pd.DataFrame(rows)


# Langkah 4: Data referensi harga pasar mingguan (223 baris)
def build_market_prices(rng):
    rows, idx = [], 1
    for week in range(4):
        snap_date = BASE_DATE - timedelta(days=(3 - week) * 7)
        for product, spec in COMMODITIES.items():
            mid = (spec["base_price"][0] + spec["base_price"][1]) / 2
            for area in AREAS:
                ref_price = int(round((mid * rng.uniform(0.93, 1.07)) / 100.0) * 100)
                trend = rng.choice(["Naik", "Stabil", "Turun"])
                demand = rng.choice(["Rendah", "Sedang", "Tinggi"])
                rows.append({
                    "market_id": f"MKT-{idx:03d}",
                    "product": product,
                    "area": messy_area(rng, area),
                    "price_date": messy_date(rng, snap_date),
                    "ref_price_per_kg": messy_price(rng, ref_price),
                    "demand_level": demand,
                    "price_trend": trend,
                    "market_note": f"Harga acuan {product} di {area} pada {snap_date.isoformat()} cenderung {trend.lower()} dengan permintaan {demand.lower()}.",
                })
                idx += 1

    peaks = [
        ("Cabai Merah Besar", "Malang", BASE_DATE, 35500, "Tinggi", "Naik", "Permintaan UMKM sambal meningkat menjelang akhir pekan."),
        ("Bawang Merah", "Nganjuk", BASE_DATE, 31500, "Tinggi", "Naik", "Serapan pedagang besar luar kota meningkat."),
        ("Tomat", "Batu", BASE_DATE, 10500, "Tinggi", "Stabil", "Kualitas panen dataran tinggi banyak dicari restoran."),
    ]
    for prod, area, pdate, rprice, dem, trd, mnote in peaks:
        rows.append({
            "market_id": f"MKT-{idx:03d}",
            "product": prod,
            "area": area,
            "price_date": pdate.isoformat(),
            "ref_price_per_kg": rprice,
            "demand_level": dem,
            "price_trend": trd,
            "market_note": mnote,
        })
        idx += 1
    return pd.DataFrame(rows)


# Langkah 5: Data listing panen (709 listing + variasi kotor & outlier di raw)
def build_listings(rng, suppliers_clean):
    clean_rows, raw_rows = [], []
    commodity_names = list(COMMODITIES.keys())

    for i in range(1, NUM_LISTINGS + 1):
        lst_id = f"LST-{i:03d}"
        sup = suppliers_clean.iloc[rng.randrange(len(suppliers_clean))]
        prod_weights = AREA_COMMODITY_WEIGHTS.get(sup["area"], [1 / len(commodity_names)] * len(commodity_names))
        product = rng.choices(commodity_names, weights=prod_weights)[0]
        spec = COMMODITIES[product]

        variety = rng.choice(spec["varieties"])
        grade = rng.choices(GRADES, weights=[0.35, 0.45, 0.20])[0]
        lo_q, hi_q = spec["qty_range"]
        raw_q = rng.triangular(lo_q, hi_q, lo_q + (hi_q - lo_q) * 0.22)
        qty = max(50, int(round(raw_q / 50.0) * 50))
        min_order = max(50, int(qty * rng.choice([0.2, 0.3, 0.5])))
        base_p = rng.randint(spec["base_price"][0], spec["base_price"][1])
        price = int(round((base_p * GRADE_PRICE_MULT[grade]) / 100.0) * 100)
        avail_date = BASE_DATE + timedelta(days=rng.randint(0, 14))
        harvest_age = rng.randint(0, 4)
        moisture = round(rng.uniform(75.0, 88.0), 1) if spec["perishable"] else round(rng.uniform(11.0, 18.0), 1)
        packaging = rng.choice(spec["packagings"])
        is_sorted = "Ya" if grade in ("A", "B") or rng.random() < 0.4 else "Tidak"

        desc = (
            f"Panen {product} varietas {variety} di {sup['area']}. "
            f"Mutu Grade {grade}, stok {qty} kg, umur panen {harvest_age} hari, dikemas {packaging}. "
            f"{'Sudah disortir rapi.' if is_sorted == 'Ya' else 'Belum disortir ulang.'} Siap mulai {avail_date.isoformat()}."
        )
        clean_row = {
            "listing_id": lst_id,
            "supplier_id": sup["supplier_id"],
            "product": product,
            "variety": variety,
            "quantity_kg": qty,
            "min_order_kg": min_order,
            "grade": grade,
            "price_per_kg": price,
            "available_date": avail_date.isoformat(),
            "harvest_age_days": harvest_age,
            "moisture_pct": moisture,
            "packaging": packaging,
            "is_sorted": is_sorted,
            "description": desc,
        }
        clean_rows.append(clean_row)

        raw_row = dict(clean_row)
        prod_val = rng.choice(spec["aliases"]) if rng.random() < 0.12 else product
        raw_row["product"] = messy_typo(rng, prod_val)
        raw_row["variety"] = None if rng.random() < 0.08 else variety
        pkg_val = rng.choice(PACKAGING_ALIASES[packaging]) if rng.random() < 0.12 else packaging
        raw_row["packaging"] = None if rng.random() < 0.10 else messy_typo(rng, pkg_val)
        raw_row["quantity_kg"] = messy_qty(rng, qty)
        raw_row["price_per_kg"] = messy_price(rng, price)
        raw_row["min_order_kg"] = None if rng.random() < 0.12 else min_order
        raw_row["grade"] = None if rng.random() < 0.06 else messy_grade(rng, grade)
        raw_row["available_date"] = messy_date(rng, avail_date)
        raw_row["moisture_pct"] = None if rng.random() < 0.12 else moisture
        raw_row["description"] = f" {desc}  " if rng.random() < 0.2 else desc

        # Suntikkan ~3% outlier/anomali untuk tahap pembersihan
        if rng.random() < 0.03:
            roll = rng.random()
            if roll < 0.30:
                raw_row["price_per_kg"] = int(price / 100)
            elif roll < 0.55:
                raw_row["price_per_kg"] = int(price * 10)
            elif roll < 0.80:
                raw_row["quantity_kg"] = -abs(qty)
            else:
                raw_row["min_order_kg"] = qty + 500
        raw_rows.append(raw_row)

    return pd.DataFrame(clean_rows), inject_duplicates(rng, pd.DataFrame(raw_rows))


# Langkah 6: Data permintaan buyer (311 request)
def build_buyer_requests(rng, buyers_clean):
    clean_rows, raw_rows = [], []
    commodity_names = list(COMMODITIES.keys())

    buyer_activity_weights = [rng.uniform(0.5, 2.5) for _ in range(len(buyers_clean))]

    for i in range(1, NUM_BUYER_REQUESTS + 1):
        req_id = f"REQ-{i:03d}"
        buyer = buyers_clean.iloc[rng.choices(range(len(buyers_clean)), weights=buyer_activity_weights)[0]]
        b_type = buyer["buyer_type"]
        prod_weights = BUYER_TYPE_COMMODITY_WEIGHTS.get(b_type, [1 / len(commodity_names)] * len(commodity_names))
        product = rng.choices(commodity_names, weights=prod_weights)[0]
        spec = COMMODITIES[product]
        target_area = buyer["base_area"] if rng.random() < 0.80 else AREAS[rng.randrange(len(AREAS))]

        if b_type == "Pasar Induk":
            min_grade = rng.choice(["B", "C"])
            needed_kg = rng.randrange(400, min(spec["qty_range"][1], 2800) + 1, 50)
            price_factor = rng.uniform(0.92, 1.04)
            delivery_req = rng.random() < 0.45
            max_dist = rng.choice([80, 120, 180])
        elif b_type == "UMKM Olahan":
            min_grade = rng.choice(["A", "B"])
            needed_kg = rng.randrange(150, min(spec["qty_range"][1], 1400) + 1, 50)
            price_factor = rng.uniform(1.00, 1.15)
            delivery_req = rng.random() < 0.65
            max_dist = rng.choice([60, 100, 150])
        elif b_type == "Restoran/Katering":
            min_grade = "A"
            needed_kg = rng.randrange(100, min(spec["qty_range"][1], 650) + 1, 50)
            price_factor = rng.uniform(1.05, 1.20)
            delivery_req = rng.random() < 0.80
            max_dist = rng.choice([30, 60, 90])
        else:
            min_grade = rng.choice(["A", "B"])
            needed_kg = rng.randrange(500, spec["qty_range"][1] + 1, 50)
            price_factor = rng.uniform(0.95, 1.08)
            delivery_req = rng.random() < 0.35
            max_dist = rng.choice([120, 200, 280])

        mid_price = (spec["base_price"][0] + spec["base_price"][1]) / 2
        max_price = int(round((mid_price * price_factor) / 100.0) * 100)
        needed_date = BASE_DATE + timedelta(days=rng.randint(2, 16))
        repeat_pot = "Ya" if b_type in ("UMKM Olahan", "Restoran/Katering") or rng.random() < 0.4 else "Tidak"
        note = (
            f"{buyer['buyer_name']} ({b_type}) membutuhkan {product} minimal Grade {min_grade} "
            f"sekitar {needed_kg} kg di {target_area}. "
            f"{'Wajib diantar ke gudang.' if delivery_req else 'Bisa jemput jika volume sesuai.'} Jarak maksimal {max_dist} km."
        )

        clean_row = {
            "request_id": req_id,
            "buyer_id": buyer["buyer_id"],
            "target_area": target_area,
            "product": product,
            "needed_kg": needed_kg,
            "min_grade": min_grade,
            "max_price_per_kg": max_price,
            "needed_date": needed_date.isoformat(),
            "delivery_required": "Ya" if delivery_req else "Tidak",
            "max_distance_km": max_dist,
            "repeat_order_potential": repeat_pot,
            "notes": note,
        }
        clean_rows.append(clean_row)

        raw_row = dict(clean_row)
        raw_row["target_area"] = messy_area(rng, target_area)
        raw_row["product"] = messy_typo(rng, rng.choice(spec["aliases"]) if rng.random() < 0.08 else product)
        raw_row["needed_kg"] = messy_qty(rng, needed_kg)
        raw_row["min_grade"] = messy_grade(rng, min_grade)
        raw_row["max_price_per_kg"] = messy_price(rng, max_price)
        raw_row["needed_date"] = messy_date(rng, needed_date)
        raw_row["notes"] = None if rng.random() < 0.07 else note
        raw_rows.append(raw_row)

    return pd.DataFrame(clean_rows), inject_duplicates(rng, pd.DataFrame(raw_rows))


# Langkah 7: Riwayat interaksi transaksi (1999 baris)
def build_interactions(rng, suppliers_clean, buyers_clean, listings_clean, requests_clean):
    sup_map = suppliers_clean.set_index("supplier_id").to_dict("index")
    buy_map = buyers_clean.set_index("buyer_id").to_dict("index")
    rows = []

    req_weights = [rng.uniform(0.4, 2.5) for _ in range(len(requests_clean))]

    for i in range(1, NUM_INTERACTIONS + 1):
        req = requests_clean.iloc[rng.choices(range(len(requests_clean)), weights=req_weights)[0]]
        same_prod = listings_clean[listings_clean["product"] == req["product"]]
        if len(same_prod) > 0 and rng.random() < 0.92:
            lst = same_prod.iloc[rng.randrange(len(same_prod))]
        else:
            lst = listings_clean.iloc[rng.randrange(len(listings_clean))]

        sup = sup_map[lst["supplier_id"]]
        buyer = buy_map[req["buyer_id"]]
        dist_km = haversine_km(AREA_COORDS[sup["area"]], AREA_COORDS[req["target_area"]])

        score, pos, neg = 0.0, [], []

        if lst["product"] == req["product"]:
            score += 2.0
        else:
            score -= 4.5
            neg.append("komoditas tidak sesuai")

        if lst["quantity_kg"] >= req["needed_kg"]:
            score += 1.1
            pos.append("stok mencukupi")
        else:
            score -= 1.0
            neg.append("volume kurang dari kebutuhan")

        if GRADE_RANK[lst["grade"]] >= GRADE_RANK[req["min_grade"]]:
            score += 1.1
            pos.append("grade memenuhi standar")
        else:
            score -= 1.7 if buyer["quality_strictness"] == "Tinggi" else 0.7
            neg.append("grade di bawah permintaan")

        price_ratio = lst["price_per_kg"] / max(1, req["max_price_per_kg"])
        if price_ratio <= 1.0:
            score += 1.3
            pos.append("harga masuk anggaran")
        elif price_ratio <= 1.08:
            score -= 0.5 if buyer["buyer_type"] in ("UMKM Olahan", "Restoran/Katering") else 1.3
            neg.append("harga sedikit di atas anggaran")
        else:
            score -= 2.2
            neg.append("harga terlalu tinggi")

        pay_gap = buyer["payment_term_days"] - sup["preferred_payment_days"]
        if pay_gap <= 0:
            score += 0.6
            pos.append("termin bayar cocok")
        elif pay_gap >= 7:
            score -= 1.1
            neg.append("tempo pembayaran terlalu lama bagi petani")

        if req["delivery_required"] == "Ya" and sup["can_deliver"] == "Tidak":
            score -= 1.1
            neg.append("tidak tersedia armada antar")

        if dist_km <= req["max_distance_km"]:
            score += 0.5
        else:
            score -= 0.8
            neg.append("jarak pengiriman melampaui batas")

        if COMMODITIES[lst["product"]]["perishable"]:
            if "Keranjang" in lst["packaging"] and lst["harvest_age_days"] <= 2:
                score += 0.6
                pos.append("panen segar & kemasan berventilasi")
            elif "Karung" in lst["packaging"] or lst["harvest_age_days"] >= 3:
                score -= 0.9
                neg.append("risiko susut/lembap saat kirim")

        score += rng.gauss(0, 0.55)
        matched = 1 if score >= 2.2 else 0

        if matched == 1:
            outcome = "deal_selesai"
            agreed_price = int(round((lst["price_per_kg"] * rng.uniform(0.96, 1.00)) / 100.0) * 100)
            q_rating = rng.choices([3, 4, 5], weights=[0.15, 0.45, 0.40])[0]
            note = f"Deal selesai: {', '.join(pos[:2]) or 'harga dan mutu disepakati'}."
        else:
            agreed_price = None
            q_rating = rng.choices([1, 2, 3], weights=[0.30, 0.45, 0.25])[0]
            neg_text = " ".join(neg)
            if "harga" in neg_text:
                outcome = "tidak_cocok_harga"
            elif "grade" in neg_text or "lembap" in neg_text:
                outcome = "ditolak_mutu"
            elif "antar" in neg_text or "jarak" in neg_text:
                outcome = "batal_logistik"
            elif "tempo" in neg_text:
                outcome = "batal_pembayaran"
            else:
                outcome = "negosiasi_gagal"
            note = f"Belum deal ({outcome}): {', '.join(neg[:2]) or 'syarat belum bertemu'}."

        rows.append({
            "interaction_id": f"INT-{i:04d}",
            "request_id": req["request_id"],
            "listing_id": lst["listing_id"],
            "matched": matched,
            "outcome_status": outcome,
            "agreed_price_per_kg": agreed_price,
            "quality_rating": q_rating,
            "feedback_note": None if rng.random() < 0.10 else note,
        })
    return pd.DataFrame(rows)


# Langkah 8: Panduan mutu komoditas & logistik desa untuk korpus RAG (103 baris)
def build_commodity_guides():
    rows, idx = [], 1
    topics = [
        ("Sortir Mutu", "Pastikan ukuran dan tingkat kematangan seragam sesuai kelas mutu."),
        ("Pengemasan", "Pilih kemasan yang menjaga sirkulasi udara atau kekeringan kadar air."),
        ("Penyimpanan Desa", "Simpan di tempat teduh berventilasi sebelum armada penjemput tiba."),
        ("Strategi Harga", "Bandingkan harga jual dengan harga acuan kabupaten agar tetap kompetitif."),
    ]
    grade_detail = {
        "A": "cacat fisik <2%, bersih dari kotoran/daun",
        "B": "cacat fisik maksimal 8%, layak pasar induk & UMKM",
        "C": "campuran ukuran, cocok untuk olahan cepat dengan harga ekonomis",
    }
    for prod in COMMODITIES:
        for grd in GRADES:
            for topic, advice in topics:
                rows.append({
                    "guide_id": f"GUIDE-{idx:03d}",
                    "product": prod,
                    "grade": grd,
                    "quality_standard": f"[{topic}] {prod} Grade {grd}: {grade_detail[grd]}.",
                    "handling_note": f"{advice} Khusus {prod} Grade {grd}, jaga transparansi kondisi panen saat menawarkan ke buyer.",
                })
                idx += 1

    for area in AREAS:
        rows.append({
            "guide_id": f"GUIDE-{idx:03d}",
            "product": "Umum",
            "grade": "Semua",
            "quality_standard": f"Profil Logistik {area}: Koordinasikan titik kumpul desa untuk menggabungkan muatan pikap agar biaya per kg lebih hemat.",
            "handling_note": f"Pemasok di {area} disarankan mencantumkan kesiapan akses jalan (pikap/truk) dan jadwal bongkar yang jelas.",
        })
        idx += 1

    buyer_tips = [
        ("Pasar Induk", "Pasar Induk mengutamakan volume besar, harga kompetitif, dan ketepatan waktu bongkar dini hari."),
        ("UMKM Olahan", "UMKM Olahan mengutamakan konsistensi kadar air/kesegaran dan kemasan bersih tanpa busuk."),
        ("Restoran/Katering", "Restoran/Katering membutuhkan Grade A seragam dengan pengantaran tepat waktu."),
        ("Grosir", "Pembeli Grosir sering bersedia menjemput di desa jika volume minimal muatan pikap/truk terpenuhi."),
    ]
    protocols = [
        "Transparansi spesifikasi panen (grade jujur, umur panen, dan kemasan) membantu petani mengurangi ketergantungan terhadap tengkulak.",
        "Untuk Cabai Merah Besar dan Tomat, hindari karung plastik tertutup pada pengiriman jarak jauh >60 km karena memicu pembusukan.",
        "Penggunaan keranjang bambu atau plastik berventilasi menjaga kesegaran produk hortikultura hingga 2 hari lebih lama.",
        "Untuk Jagung Pipilan dan Gabah Kering Panen, ukur kadar air sebelum dikemas karung agar tidak ditolak karena berjamur.",
        "Jika buyer meminta tempo pembayaran 7 hari sedangkan petani butuh tunai, negosiasikan uang muka (DP) saat serah terima.",
        "Menggabungkan panen 2-3 kelompok tani dalam satu kecamatan memudahkan memenuhi syarat minimum order buyer grosir.",
        "Catat riwayat penolakan mutu sebelumnya agar kesalahan kemasan atau sortir tidak terulang pada transaksi berikutnya.",
        "Harga jual sedikit di bawah harga pasar kabupaten mempercepat transaksi untuk panen berumur >2 hari.",
    ]
    for i in range(32):
        if i < 4:
            btype, desc = buyer_tips[i]
            std = f"Karakter Buyer {btype}: {desc}"
            note = f"Sesuaikan penawaran dan kemasan jika menargetkan segmen {btype}."
        else:
            std = f"Panduan Praktis #{i - 3}: {protocols[(i - 4) % len(protocols)]}"
            note = "Gunakan informasi ini sebagai acuan persiapan sebelum mengirim penawaran ke buyer."
        rows.append({
            "guide_id": f"GUIDE-{idx:03d}",
            "product": "Umum",
            "grade": "Semua",
            "quality_standard": std,
            "handling_note": note,
        })
        idx += 1
    return pd.DataFrame(rows)


def main():
    rng = random.Random(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    suppliers_clean, suppliers_raw = build_suppliers(rng)
    buyers_clean, buyers_raw = build_buyers(rng)
    routes_df = build_logistics_routes()
    market_prices_df = build_market_prices(rng)
    listings_clean, listings_raw = build_listings(rng, suppliers_clean)
    requests_clean, requests_raw = build_buyer_requests(rng, buyers_clean)
    interactions_df = build_interactions(rng, suppliers_clean, buyers_clean, listings_clean, requests_clean)
    guides_df = build_commodity_guides()

    suppliers_raw.to_csv(RAW_DIR / "suppliers.csv", index=False)
    buyers_raw.to_csv(RAW_DIR / "buyers.csv", index=False)
    routes_df.to_csv(RAW_DIR / "logistics_routes.csv", index=False)
    market_prices_df.to_csv(RAW_DIR / "market_prices.csv", index=False)
    listings_raw.to_csv(RAW_DIR / "listings.csv", index=False)
    requests_raw.to_csv(RAW_DIR / "buyer_requests.csv", index=False)
    interactions_df.to_csv(RAW_DIR / "interactions.csv", index=False)
    guides_df.to_csv(RAW_DIR / "commodity_guides.csv", index=False)

    print("Data sintetis untuk demonstrasi (bukan data transaksi nyata) selesai dibuat:")
    print(f"- commodity_guides.csv : {len(guides_df)} baris")
    print(f"- buyers.csv           : {len(buyers_raw)} baris")
    print(f"- suppliers.csv        : {len(suppliers_raw)} baris")
    print(f"- logistics_routes.csv : {len(routes_df)} baris")
    print(f"- market_prices.csv    : {len(market_prices_df)} baris")
    print(f"- buyer_requests.csv   : {len(requests_raw)} baris")
    print(f"- listings.csv         : {len(listings_raw)} baris")
    print(f"- interactions.csv     : {len(interactions_df)} baris")


if __name__ == "__main__":
    main()
