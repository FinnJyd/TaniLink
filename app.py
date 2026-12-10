
"""
TaniLink — Corporate Agritech E-Commerce Website

Run:
    streamlit run app.py

Required CSV in data/processed:
- listings_clean.csv
- buyer_requests_clean.csv
- interactions_clean.csv
- market_prices_clean.csv
- suppliers_clean.csv

Optional modules:
- src.tab_harga.render_tab(input_petani)
- src.tab_buyer.render_tab(input_petani)
- src.tab_deal.render_tab(input_petani)
- src.tab_chatbot.render_tab(input_petani)
"""

from pathlib import Path
from datetime import date
import importlib
import textwrap
from html import escape

import altair as alt
import pandas as pd
import streamlit as st


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="TaniLink | Connecting Agriculture",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "processed"

GREEN = "#245B43"
DARK = "#153A2D"
MINT = "#EAF2EB"
GOLD = "#D8B56D"
INK = "#1D2C25"
MUTED = "#718078"
LINE = "#E5EAE5"


# =========================================================
# IMAGE SOURCES
# =========================================================

# Foto cadangan berupa lanskap pertanian.
# Digunakan agar produk yang fotonya gagal dimuat
# tidak berubah menjadi foto komoditas yang salah.

IMAGE_FARM = (
    "https://images.unsplash.com/photo-1500382017468-9049fed747ef"
    "?auto=format&fit=crop&w=1800&q=90"
)

# Gabah kering / padi yang masih memiliki kulit.
IMAGE_GABAH = (
    "https://greenboiler.vn/vnt_upload/news/05_2025/hat_lua.jpg"
)

# Beras.
IMAGE_RICE = (
    "https://images.unsplash.com/photo-1586201375761-83865001e31c"
    "?auto=format&fit=crop&w=1200&q=85"
)

# Cabai merah.
IMAGE_CHILI = (
    "https://cdn.salla.sa/oqYdG/"
    "rkKBSDjtTMgjBYIevqJ3WpcdZmtbTfL7Tbpi3i7b.png"
)

# Bawang merah.
IMAGE_SHALLOT = (
    "https://cpimg.tistatic.com/05496176/b/4/"
    "Podisu-Hybrid-Shallot-Onion.jpg"
)

# Bawang putih.
IMAGE_GARLIC = (
    "https://www.chicagobotanic.org/sites/default/files/"
    "inline-images/garlic2_600x600.jpg"
)

# Jagung.
IMAGE_CORN = (
    "https://images.unsplash.com/photo-1551754655-cd27e38d2076"
    "?auto=format&fit=crop&w=1200&q=85"
)

# Tomat.
IMAGE_TOMATO = (
    "https://images.unsplash.com/photo-1546094096-0df4bcaaa337"
    "?auto=format&fit=crop&w=1200&q=85"
)

# Sayuran campur.
IMAGE_VEGETABLE = (
    "https://images.unsplash.com/photo-1540420773420-3366772f4999"
    "?auto=format&fit=crop&w=1200&q=85"
)

# Buah.
IMAGE_FRUIT = (
    "https://images.unsplash.com/photo-1619566636858-adf3ef46400b"
    "?auto=format&fit=crop&w=1200&q=85"
)

# Komoditas perkebunan.
IMAGE_PLANTATION = (
    "https://images.unsplash.com/photo-1500382017468-9049fed747ef"
    "?auto=format&fit=crop&w=1200&q=85"
)


# =========================================================
# DATA LOADING
# =========================================================

@st.cache_data
def load_data():

    files = {
        "listings": "listings_clean.csv",
        "requests": "buyer_requests_clean.csv",
        "interactions": "interactions_clean.csv",
        "market": "market_prices_clean.csv",
        "suppliers": "suppliers_clean.csv",
    }

    result = {}
    missing = []

    for key, filename in files.items():

        path = DATA_DIR / filename

        if not path.exists():
            missing.append(filename)
        else:
            result[key] = pd.read_csv(path)

    if missing:

        raise FileNotFoundError(
            "File berikut belum ditemukan di data/processed: "
            + ", ".join(missing)
        )

    return result


# =========================================================
# GENERAL HELPERS
# =========================================================

def to01(series):

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["1", "1.0", "true", "yes", "ya"])
        .astype(int)
    )


def rupiah(value):

    try:

        number = float(value)

        if pd.isna(number):
            return "—"

        return (
            "Rp "
            + f"{number:,.0f}".replace(",", ".")
        )

    except (TypeError, ValueError):

        return "—"


def safe_text(value, default="—"):

    if value is None:
        return default

    try:

        if pd.isna(value):
            return default

    except (TypeError, ValueError):
        pass

    result = str(value).strip()

    return result if result else default


def html(value):

    st.html(textwrap.dedent(value).strip())


def change_page(page):

    st.session_state["current_page"] = page
    st.rerun()


# =========================================================
# CATEGORY MAPPING
# =========================================================

CATEGORY_KEYWORDS = {

    "Sayuran": [
        "cabai",
        "cabe",
        "bawang",
        "tomat",
        "kentang",
        "wortel",
        "kubis",
        "kol",
        "terong",
        "bayam",
        "kangkung",
        "sawi",
        "selada",
        "brokoli",
        "sayur",
    ],

    "Buah-buahan": [
        "mangga",
        "jeruk",
        "apel",
        "pisang",
        "buah",
        "semangka",
        "melon",
        "pepaya",
        "nanas",
        "anggur",
    ],

    "Beras & Padi": [
        "gabah",
        "padi",
        "beras",
        "rice",
        "paddy",
    ],

    "Palawija": [
        "jagung",
        "kedelai",
        "kacang",
        "singkong",
        "ubi",
    ],

    "Perkebunan": [
        "kopi",
        "kakao",
        "teh",
        "karet",
        "kelapa",
        "cengkeh",
        "vanili",
        "lada",
    ],
}


CATEGORY_IMAGES = {

    "Sayuran": IMAGE_VEGETABLE,

    "Buah-buahan": IMAGE_FRUIT,

    "Beras & Padi": IMAGE_GABAH,

    "Palawija": IMAGE_CORN,

    "Perkebunan": IMAGE_PLANTATION,
}


def get_category(product):

    name = safe_text(product, "").lower()

    for category, keywords in CATEGORY_KEYWORDS.items():

        if any(keyword in name for keyword in keywords):
            return category

    return "Lainnya"


# =========================================================
# PRODUCT IMAGE MAPPING
# =========================================================

def product_image(product):

    name = safe_text(product, "").lower()

    # -----------------------------------------------------
    # 1. GABAH KERING PANEN
    # Diperiksa sebelum beras dan padi umum.
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "gabah",
        "paddy",
    ]):

        return IMAGE_GABAH

    # -----------------------------------------------------
    # 2. CABAI MERAH
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "cabai",
        "cabe",
        "chili",
        "chilli",
        "pepper",
    ]):

        return IMAGE_CHILI

    # -----------------------------------------------------
    # 3. BAWANG MERAH
    # Diperiksa sebelum kata bawang umum.
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "bawang merah",
        "shallot",
        "red onion",
    ]):

        return IMAGE_SHALLOT

    # -----------------------------------------------------
    # 4. BAWANG PUTIH
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "bawang putih",
        "garlic",
    ]):

        return IMAGE_GARLIC

    # -----------------------------------------------------
    # 5. BERAS
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "beras",
        "rice",
    ]):

        return IMAGE_RICE

    # -----------------------------------------------------
    # 6. JAGUNG
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "jagung",
        "corn",
    ]):

        return IMAGE_CORN

    # -----------------------------------------------------
    # 7. TOMAT
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "tomat",
        "tomato",
    ]):

        return IMAGE_TOMATO

    # -----------------------------------------------------
    # 8. WORTEL
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "wortel",
        "carrot",
    ]):

        return (
            "https://images.unsplash.com/photo-1757332914679-0906a57881e1"
            "?auto=format&fit=crop&w=1200&q=85"
        )

    # -----------------------------------------------------
    # 9. KENTANG
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "kentang",
        "potato",
    ]):

        return (
            "https://images.unsplash.com/photo-1673533548476-2674de9560e7"
            "?auto=format&fit=crop&w=1200&q=85"
        )

    # -----------------------------------------------------
    # 10. BUAH-BUAHAN
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "mangga",
        "mango",
        "jeruk",
        "orange",
        "apel",
        "apple",
        "pisang",
        "banana",
        "semangka",
        "melon",
        "pepaya",
        "nanas",
        "anggur",
        "buah",
        "fruit",
    ]):

        return IMAGE_FRUIT

    # -----------------------------------------------------
    # 11. SAYURAN LAINNYA
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "kubis",
        "kol",
        "cabbage",
        "terong",
        "eggplant",
        "bayam",
        "kangkung",
        "sawi",
        "selada",
        "brokoli",
        "sayur",
        "vegetable",
        "spinach",
        "lettuce",
    ]):

        return IMAGE_VEGETABLE

    # -----------------------------------------------------
    # 12. PERKEBUNAN
    # -----------------------------------------------------

    if any(keyword in name for keyword in [
        "kopi",
        "coffee",
        "kakao",
        "cocoa",
        "teh",
        "tea",
        "karet",
        "kelapa",
        "cengkeh",
        "vanili",
        "lada",
    ]):

        return IMAGE_PLANTATION

    # -----------------------------------------------------
    # 13. DEFAULT IMAGE
    # Produk yang tidak dikenali menggunakan foto pertanian.
    # Tidak lagi menggunakan foto sayuran campur.
    # -----------------------------------------------------

    return IMAGE_FARM


def product_image_fallback(product):

    # Cadangan berupa foto pertanian umum.
    # Tidak menggunakan gambar komoditas yang berbeda.

    return IMAGE_FARM


# =========================================================
# DESIGN SYSTEM
# =========================================================

CSS = """
<style>

@import url(
'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap'
);

:root {
    --green: #245B43;
    --fresh: #79A52B;
    --dark: #153A2D;
    --mint: #EAF2EB;
    --cream: #F7F8F3;
    --gold: #D8B56D;
    --text: #46564B;
    --white: #FFFFFF;
    --line: #E5EAE5;
}

html,
body,
[class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: var(--text);
}

.stApp {
    background: var(--cream);
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stToolbar"],
footer {
    visibility: hidden;
}

.block-container {
    max-width: 1440px;
    padding: 0 4rem 3rem 4rem;
}

h1,
h2,
h3 {
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -.04em;
}

h1,
h2 {
    color: var(--dark) !important;
    font-weight: 800 !important;
}

p {
    line-height: 1.7;
}

/* =========================================================
   BRAND HEADER
========================================================= */

.brandbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--fresh);
    border-radius: 8px 8px 0 0;
    padding: 10px 22px;
    min-height: 66px;
}

.brand {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 5px 0;
}

.brand-icon {
    width: 42px;
    height: 42px;
    border-radius: 50%;
    background: white;
    color: var(--green);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
}

.brand-title {
    font-family: 'Manrope';
    font-weight: 800;
    color: white;
    font-size: 21px;
    line-height: 1;
}

.brand-sub {
    font-size: 9px;
    color: #EFF7DF;
    letter-spacing: .15em;
    text-transform: uppercase;
    margin-top: 5px;
}

/* =========================================================
   NAVIGATION
========================================================= */

.stButton button {
    border-radius: 6px !important;
    font-weight: 700 !important;
    font-size: 11px !important;
    padding: 11px 10px !important;
    min-height: 39px;
    background: white !important;
    color: var(--dark) !important;
    border: 1px solid var(--line) !important;
    transition: all .2s ease !important;
}

.stButton button:hover {
    border-color: var(--green) !important;
    color: var(--green) !important;
    background: var(--mint) !important;
}

.stButton button[kind="primary"] {
    background: var(--green) !important;
    color: white !important;
    border-color: var(--green) !important;
}

/* =========================================================
   HERO
========================================================= */

.hero {
    min-height: 455px;
    border-radius: 0 0 8px 8px;
    overflow: hidden;
    position: relative;
    display: flex;
    align-items: center;
    background-image:
        linear-gradient(
            90deg,
            rgba(9,31,23,.84) 0%,
            rgba(9,31,23,.57) 48%,
            rgba(9,31,23,.12) 100%
        ),
        url('https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1800&q=85');
    background-size: cover;
    background-position: center 52%;
}

.hero-inner {
    padding: 60px 7%;
    max-width: 790px;
    color: white;
}

.hero-kicker {
    display: inline-block;
    padding: 8px 13px;
    border: 1px solid rgba(255,255,255,.35);
    border-radius: 30px;
    background: rgba(255,255,255,.10);
    font-size: 10px;
    letter-spacing: .18em;
    font-weight: 800;
    text-transform: uppercase;
    color: #D7E8D9;
}

.hero h1 {
    font-size: clamp(40px, 5.2vw, 64px) !important;
    line-height: 1.08;
    color: white !important;
    margin-top: 20px;
    margin-bottom: 20px;
}

.hero-copy {
    font-size: 14px;
    line-height: 1.9;
    color: #E5EEE7;
    max-width: 570px;
}

.hero-tag {
    display: inline-block;
    margin-top: 22px;
    padding: 9px 13px;
    border: 1px solid rgba(255,255,255,.35);
    background: rgba(255,255,255,.10);
    color: white;
    font-size: 10px;
    letter-spacing: .08em;
    text-transform: uppercase;
}

/* =========================================================
   SECTION
========================================================= */

.section {
    padding: 48px 0 18px 0;
}

.eyebrow {
    font-size: 10px;
    font-weight: 800;
    color: var(--green);
    text-transform: uppercase;
    letter-spacing: .2em;
    margin-bottom: 12px;
}

.section-title {
    font-family: 'Manrope';
    font-size: 34px;
    line-height: 1.2;
    font-weight: 800;
    color: var(--dark);
    letter-spacing: -.045em;
}

.category-grid-title {
    font-family: 'Manrope';
    font-size: 27px;
    font-weight: 800;
    color: var(--dark);
    margin-bottom: 10px;
    letter-spacing: -.04em;
}

.section-copy {
    font-size: 13px;
    line-height: 1.9;
    color: #68776E;
    max-width: 650px;
}

/* =========================================================
   CATEGORY CARDS
========================================================= */

.category-card {
    height: 155px;
    border-radius: 9px;
    overflow: hidden;
    position: relative;
    background-size: cover;
    background-position: center;
    display: flex;
    align-items: flex-end;
    padding: 14px;
    box-shadow: 0 4px 15px rgba(0,0,0,.09);
    transition: transform .2s ease;
}

.category-card:hover {
    transform: translateY(-5px);
}

.category-card-title {
    color: white;
    font-family: 'Manrope';
    font-size: 15px;
    font-weight: 800;
    text-shadow: 0 2px 7px rgba(0,0,0,.4);
}

.category-card-count {
    color: white;
    font-size: 10px;
    margin-top: 3px;
}

/* =========================================================
   FEATURED PRODUCTS
========================================================= */

.featured-card {
    background: white;
    border: 1px solid #E7EBE6;
    border-radius: 9px;
    overflow: hidden;
    margin-bottom: 18px;
    box-shadow: 0 4px 15px rgba(21,58,45,.05);
    transition: transform .2s ease, box-shadow .2s ease;
}

.featured-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 10px 22px rgba(21,58,45,.10);
}

.featured-image {
    width: 100%;
    height: 175px;
    background-size: cover;
    background-position: center;
    background-color: #EAF2EB;
}

.featured-content {
    padding: 15px 17px 18px;
}

.featured-name {
    font-family: 'Manrope';
    font-size: 16px;
    font-weight: 800;
    color: #153A2D;
    margin-bottom: 5px;
}

.featured-location {
    font-size: 10px;
    color: #829087;
    margin-bottom: 12px;
}

.featured-price {
    font-size: 19px;
    font-weight: 800;
    color: #245B43;
}

.featured-info {
    border-top: 1px solid #E8EDE8;
    margin-top: 12px;
    padding-top: 10px;
    font-size: 10px;
    color: #718078;
    line-height: 1.9;
}

/* =========================================================
   STATISTICS
========================================================= */

.stats-band {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0;
    background: var(--dark);
    color: white;
    padding: 30px 25px;
    margin-top: 28px;
    border-radius: 8px 8px 0 0;
}

.stat {
    padding: 8px 25px;
    border-right: 1px solid rgba(255,255,255,.17);
}

.stat:last-child {
    border: 0;
}

.stat-number {
    font-family: 'Manrope';
    font-size: 34px;
    font-weight: 800;
    color: white;
}

.stat-label {
    font-size: 11px;
    color: #C4D6CA;
    margin-top: 4px;
}

.stats-note {
    padding: 10px 16px;
    background: #F5F8F5;
    border: 1px solid #E8EEE8;
    border-top: 0;
    color: #718078;
    font-size: 10px;
    text-align: right;
    border-radius: 0 0 8px 8px;
}

/* =========================================================
   CTA
========================================================= */

.home-cta {
    background: linear-gradient(110deg,#153A2D,#2E684A);
    border-radius: 8px;
    padding: 42px 5%;
    margin-top: 48px;
}

.home-cta .eyebrow {
    color: #D8B56D;
}

.home-cta h2 {
    color: white !important;
    font-size: 30px !important;
    margin-bottom: 10px;
}

.home-cta p {
    color: #D8E5DA;
    font-size: 13px;
    max-width: 550px;
}

/* =========================================================
   MARKETPLACE CARDS
========================================================= */

.market-card {
    background: white;
    border: 1px solid #E5EAE5;
    border-radius: 10px;
    overflow: hidden;
    min-height: 0;
    margin-bottom: 18px;
    box-shadow: 0 5px 18px rgba(21,58,45,.06);
    transition: transform .2s ease, box-shadow .2s ease;
}

.market-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 25px rgba(21,58,45,.12);
}

.market-card-image {
    width: 100%;
    height: 180px;
    display: block;
    background-color: #EAF2EB;
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
}

.market-card-content {
    padding: 18px 20px 20px;
}

.market-card-label {
    display: inline-block;
    color: #245B43;
    background: #EAF2EB;
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 1.2px;
    padding: 6px 9px;
    border-radius: 20px;
    margin-bottom: 10px;
}

.market-card-title {
    color: #153A2D;
    font-family: 'Manrope', sans-serif;
    font-size: 18px;
    font-weight: 800;
    margin-bottom: 3px;
}

.market-card-variety {
    color: #718078;
    font-size: 11px;
    margin-bottom: 13px;
}

.market-card-price-label {
    color: #87938B;
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 3px;
}

.market-card-price {
    color: #245B43;
    font-size: 20px;
    font-weight: 800;
    margin-bottom: 14px;
}

.market-card-detail {
    border-top: 1px solid #E5EAE5;
    padding-top: 11px;
    color: #52645A;
    font-size: 11px;
    line-height: 2;
}

.market-card-date {
    color: #87938B;
    font-size: 10px;
    margin-top: 9px;
}

/* =========================================================
   METRICS AND DATA
========================================================= */

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid var(--line);
    padding: 15px;
    border-radius: 7px;
}

div[data-testid="stMetricValue"] {
    color: var(--dark);
    font-family: 'Manrope';
    font-weight: 800;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
}

/* =========================================================
   FOOTER
========================================================= */

.footer {
    margin-top: 55px;
    padding: 27px 0;
    border-top: 1px solid var(--line);
    display: flex;
    justify-content: space-between;
    gap: 15px;
    flex-wrap: wrap;
    color: #87938B;
    font-size: 10px;
}

/* =========================================================
   RESPONSIVE
========================================================= */

@media(max-width: 850px) {

    .block-container {
        padding: 0 1rem 2rem 1rem;
    }

    .hero {
        min-height: 370px;
    }

    .hero-inner {
        padding: 38px 7%;
    }

    .stats-band {
        grid-template-columns: repeat(2,1fr);
        gap: 16px;
    }

    .stat:nth-child(2) {
        border: 0;
    }

    .section {
        padding-top: 38px;
    }

    .category-card {
        height: 120px;
    }

    .featured-image {
        height: 145px;
    }

    .market-card-image {
        height: 150px;
    }

    .market-card {
        min-height: 0;
    }
}

</style>
"""


# =========================================================
# BRAND HEADER
# =========================================================

def render_brand():

    html("""
    <div class="brandbar">

        <div class="brand">

            <div class="brand-icon">🌱</div>

            <div>

                <div class="brand-title">
                    TaniLink
                </div>

                <div class="brand-sub">
                    Agriculture • Market • Technology
                </div>

            </div>

        </div>

    </div>
    """)


# =========================================================
# HERO
# =========================================================

def render_hero():

    html("""
    <section class="hero">

        <div class="hero-inner">

            <div class="hero-kicker">
                🌱 &nbsp; Growing a smarter agricultural ecosystem
            </div>

            <h1>
                Connecting Harvests.<br>
                Creating Opportunities.
            </h1>

            <div class="hero-copy">
                TaniLink menghubungkan petani dan pembeli melalui
                informasi harga, kebutuhan pasar, serta teknologi
                analitik untuk menciptakan rantai pasok pertanian
                yang lebih transparan, efisien, dan berkelanjutan.
            </div>

            <div class="hero-tag">
                Empowering Farmers · Enabling Better Markets
            </div>

        </div>

    </section>
    """)

    left, right = st.columns([1, 1])

    with left:

        if st.button(
            "Explore Marketplace →",
            type="primary",
            key="hero_market",
            use_container_width=True,
        ):

            st.session_state["market_category_filter"] = None
            change_page("Marketplace")

    with right:

        if st.button(
            "Explore Farmer Tools",
            key="hero_farmer",
            use_container_width=True,
        ):

            change_page("For Farmers")


# =========================================================
# CATEGORY SECTION
# =========================================================

def render_categories(data):

    listings = data["listings"].copy()

    if "product" not in listings.columns:
        listings["product"] = ""

    products = (
        listings["product"]
        .fillna("")
        .astype(str)
        .str.lower()
    )

    categories = list(CATEGORY_KEYWORDS.keys())

    html("""
    <div class="section">

        <div class="eyebrow">
            Explore our categories
        </div>

        <div class="category-grid-title">
            Jelajahi Kategori Komoditas
        </div>

        <p class="section-copy">
            Temukan berbagai komoditas pertanian dari
            petani dan supplier di TaniLink.
        </p>

    </div>
    """)

    columns = st.columns(5, gap="small")

    for col, category in zip(columns, categories):

        keywords = CATEGORY_KEYWORDS[category]

        count = products.apply(
            lambda product: any(
                keyword in product for keyword in keywords
            )
        ).sum()

        image_url = CATEGORY_IMAGES[category]

        with col:

            html(f"""
            <div
                class="category-card"
                style="
                    background-image:
                    linear-gradient(
                        0deg,
                        rgba(12,35,24,.82),
                        rgba(12,35,24,.05)
                    ),
                    url('{image_url}'),
                    url('{IMAGE_FARM}');
                "
            >

                <div>

                    <div class="category-card-title">
                        {escape(category)}
                    </div>

                    <div class="category-card-count">
                        {count} Produk Tersedia
                    </div>

                </div>

            </div>
            """)

            if st.button(
                "Jelajahi →",
                key=f"category_{category}",
                use_container_width=True,
            ):

                st.session_state["market_category_filter"] = category
                st.session_state["market_page"] = 1
                change_page("Marketplace")


# =========================================================
# FEATURED PRODUCTS
# =========================================================

def render_featured_products(data):

    listings = data["listings"].copy()

    html("""
    <div class="section">

        <div class="eyebrow">
            Fresh from our farmers
        </div>

        <div class="category-grid-title">
            Produk Hasil Panen Terbaru
        </div>

        <p class="section-copy">
            Temukan hasil panen yang ditawarkan oleh
            supplier dan petani TaniLink.
        </p>

    </div>
    """)

    if listings.empty:

        st.info("Belum ada produk yang tersedia.")
        return

    products = listings.head(6)

    for row_start in range(0, len(products), 3):

        columns = st.columns(3, gap="medium")

        batch = products.iloc[
            row_start:row_start + 3
        ]

        for col, (_, item) in zip(columns, batch.iterrows()):

            with col:

                product = safe_text(
                    item.get("product"),
                    "Komoditas"
                )

                area = safe_text(
                    item.get("area")
                )

                grade = safe_text(
                    item.get("grade")
                )

                variety = safe_text(
                    item.get("variety")
                )

                quantity = safe_text(
                    item.get("quantity_kg")
                )

                price = rupiah(
                    item.get("price_per_kg")
                )

                image_url = product_image(product)
                fallback_url = product_image_fallback(product)

                html(f"""
                <div class="featured-card">

                    <div
                        class="featured-image"
                        style="
                            background-image:
                            url('{image_url}'),
                            url('{fallback_url}');
                        "
                    ></div>

                    <div class="featured-content">

                        <div class="featured-name">
                            {escape(product)}
                        </div>

                        <div class="featured-location">
                            📍 {escape(area)}
                            · Varietas {escape(variety)}
                        </div>

                        <div class="featured-price">
                            {price}
                        </div>

                        <div class="featured-info">
                            📦 Stok: {escape(quantity)} kg<br>
                            ⭐ Grade: {escape(grade)}
                        </div>

                    </div>

                </div>
                """)

    if st.button(
        "Lihat Semua Produk →",
        type="primary",
        key="featured_marketplace",
    ):

        st.session_state["market_category_filter"] = None
        st.session_state["market_page"] = 1
        change_page("Marketplace")


# =========================================================
# STATISTICS
# =========================================================

def render_stats(data):

    interactions = data["interactions"].copy()

    if len(interactions) and "matched" in interactions.columns:

        rate = to01(
            interactions["matched"]
        ).mean() * 100

    else:

        rate = 0

    html(f"""
    <div class="stats-band">

        <div class="stat">

            <div class="stat-number">
                {len(data['suppliers']):,}+
            </div>

            <div class="stat-label">
                Registered Suppliers
            </div>

        </div>

        <div class="stat">

            <div class="stat-number">
                {len(data['listings']):,}+
            </div>

            <div class="stat-label">
                Harvest Listings
            </div>

        </div>

        <div class="stat">

            <div class="stat-number">
                {len(data['requests']):,}+
            </div>

            <div class="stat-label">
                Buyer Requests
            </div>

        </div>

        <div class="stat">

            <div class="stat-number">
                {rate:.0f}%
            </div>

            <div class="stat-label">
                Successful Match Rate
            </div>

        </div>

    </div>

    <div class="stats-note">
        Prototype demonstration · Statistics based on synthetic dataset
    </div>
    """)


# =========================================================
# HOME CTA
# =========================================================

def render_home_cta():

    html("""
    <div class="home-cta">

        <div class="eyebrow">
            Grow with TaniLink
        </div>

        <h2>
            Connecting Farmers<br>
            to Better Opportunities.
        </h2>

        <p>
            Temukan peluang pasar, bandingkan informasi harga,
            dan kembangkan potensi hasil pertanian bersama TaniLink.
        </p>

    </div>
    """)

    if st.button(
        "Explore Marketplace →",
        type="primary",
        key="home_marketplace_cta",
    ):

        st.session_state["market_category_filter"] = None
        change_page("Marketplace")


# =========================================================
# ABOUT
# =========================================================

def render_about():

    left, right = st.columns([1.05, 1], gap="large")

    with left:

        html("""
        <div class="section">

            <div class="eyebrow">
                Who we are
            </div>

            <div class="section-title">
                Bridging Farmers<br>
                and Market Opportunities.
            </div>

            <p class="section-copy">
                TaniLink hadir sebagai penghubung antara hasil
                panen petani dan kebutuhan pembeli melalui
                ekosistem digital yang terintegrasi.
            </p>

            <p class="section-copy">
                Dengan memanfaatkan data pasar dan teknologi
                analitik, TaniLink membantu pengguna memahami
                pergerakan harga dan menemukan peluang penjualan.
            </p>

        </div>
        """)

        if st.button(
            "Discover TaniLink →",
            type="primary",
            key="about_explore",
        ):

            change_page("Marketplace")

    with right:

        st.image(
            IMAGE_FARM,
            width="stretch",
        )


# =========================================================
# SERVICES
# =========================================================

def render_services():

    html("""
    <div class="section">

        <div class="eyebrow">
            What we offer
        </div>

        <div class="section-title">
            Technology that moves<br>
            agriculture forward.
        </div>

        <p class="section-copy">
            Layanan terintegrasi berbasis data dan teknologi
            untuk mendukung keputusan petani dan pembeli.
        </p>

    </div>
    """)

    cards = [

        (
            "◷",
            "01",
            "Market Price Intelligence",
            "Membandingkan harga listing dengan harga acuan pasar."
        ),

        (
            "⌕",
            "02",
            "Buyer Segmentation",
            "Memahami karakteristik dan kebutuhan buyer."
        ),

        (
            "↗",
            "03",
            "Smart Deal Opportunity",
            "Mengidentifikasi potensi kecocokan penawaran dan permintaan."
        ),

        (
            "✳",
            "04",
            "AI Agricultural Assistant",
            "Mendapatkan informasi melalui chatbot berbasis dokumen."
        ),

    ]

    columns = st.columns(4, gap="medium")

    for col, (icon, number, title, desc) in zip(columns, cards):

        with col:

            html(f"""
            <div class="category-card"
                 style="
                    background:#F5F8F5;
                    border:1px solid #E8EEE8;
                    height:190px;
                    align-items:flex-start;
                    color:#153A2D;
                    background-image:none;
                 ">

                <div>

                    <div style="
                        font-size:30px;
                        color:#245B43;
                        margin-bottom:15px;
                    ">
                        {icon}
                    </div>

                    <div style="
                        font-size:9px;
                        color:#A0ACA4;
                        letter-spacing:1px;
                        margin-bottom:8px;
                    ">
                        SERVICE {number}
                    </div>

                    <div style="
                        font-family:Manrope;
                        font-size:14px;
                        font-weight:800;
                        color:#153A2D;
                    ">
                        {escape(title)}
                    </div>

                    <div style="
                        font-size:10px;
                        color:#718078;
                        margin-top:7px;
                        line-height:1.6;
                    ">
                        {escape(desc)}
                    </div>

                </div>

            </div>
            """)


# =========================================================
# MARKETPLACE
# =========================================================

def render_marketplace(data):

    html("""
    <div class="section">

        <div class="eyebrow">
            Explore the marketplace
        </div>

        <div class="section-title">
            Find the right market<br>
            for your harvest.
        </div>

        <p class="section-copy">
            Temukan komoditas pertanian berkualitas dan jelajahi
            peluang pasar berdasarkan produk, wilayah, dan kualitas.
        </p>

    </div>
    """)

    listings = data.get(
        "listings",
        pd.DataFrame()
    ).copy()

    if listings.empty:

        st.info("Belum ada listing hasil panen yang tersedia.")
        return

    required_columns = [
        "product",
        "area",
        "grade",
        "variety",
        "available_date",
        "price_per_kg",
        "quantity_kg",
    ]

    for column in required_columns:

        if column not in listings.columns:
            listings[column] = None

    # SEARCH BAR

    search_query = st.text_input(
        "Cari produk",
        placeholder="Cari cabai, bawang merah, jagung, dan lainnya...",
        key="market_search",
    )

    # CATEGORY FILTER FROM HOME

    selected_category = st.session_state.get(
        "market_category_filter"
    )

    if selected_category in CATEGORY_KEYWORDS:

        category_col, clear_col = st.columns([4, 1])

        with category_col:

            st.info(
                f"Kategori terpilih: {selected_category}"
            )

        with clear_col:

            if st.button(
                "Hapus Filter",
                key="clear_category",
                use_container_width=True,
            ):

                st.session_state["market_category_filter"] = None
                st.session_state["market_page"] = 1
                st.rerun()

    # DROPDOWN FILTER

    products = sorted(
        listings["product"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    areas = sorted(
        listings["area"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    grades = sorted(
        listings["grade"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:

        selected_product = st.selectbox(
            "Komoditas",
            ["Semua komoditas"] + products,
            key="market_product",
        )

    with c2:

        selected_area = st.selectbox(
            "Wilayah",
            ["Semua wilayah"] + areas,
            key="market_area",
        )

    with c3:

        selected_grade = st.selectbox(
            "Grade",
            ["Semua grade"] + grades,
            key="market_grade",
        )

    # FILTER SIGNATURE

    filter_signature = (
        selected_product,
        selected_area,
        selected_grade,
        selected_category,
        search_query,
    )

    if st.session_state.get(
        "market_filter_signature"
    ) != filter_signature:

        st.session_state["market_filter_signature"] = filter_signature
        st.session_state["market_page"] = 1

    # APPLY FILTER

    filtered = listings.copy()

    if selected_product != "Semua komoditas":

        filtered = filtered[
            filtered["product"].astype(str) == selected_product
        ]

    if selected_area != "Semua wilayah":

        filtered = filtered[
            filtered["area"].astype(str) == selected_area
        ]

    if selected_grade != "Semua grade":

        filtered = filtered[
            filtered["grade"].astype(str) == selected_grade
        ]

    # CATEGORY FILTER

    if selected_category in CATEGORY_KEYWORDS:

        keywords = CATEGORY_KEYWORDS[selected_category]

        category_mask = (
            filtered["product"]
            .fillna("")
            .astype(str)
            .str.lower()
            .apply(
                lambda product: any(
                    keyword in product
                    for keyword in keywords
                )
            )
        )

        filtered = filtered[category_mask]

    # SEARCH FILTER

    if search_query.strip():

        query = search_query.strip().lower()

        searchable_columns = [
            column for column in [
                "product",
                "variety",
                "area",
                "grade",
            ]
            if column in filtered.columns
        ]

        searchable_text = (
            filtered[searchable_columns]
            .fillna("")
            .astype(str)
            .agg(" ".join, axis=1)
            .str.lower()
        )

        filtered = filtered[
            searchable_text.str.contains(
                query,
                regex=False
            )
        ]

    st.markdown("---")

    info_col, total_col = st.columns([2, 1])

    with info_col:

        st.markdown("### Available Products")

        st.caption(
            "Hasil panen yang tersedia berdasarkan pilihan filter."
        )

    with total_col:

        st.metric(
            "Total Listing",
            f"{len(filtered):,}",
        )

    if filtered.empty:

        st.info(
            "Produk tidak ditemukan. Silakan ubah pilihan filter."
        )

    else:

        page_size = 6

        total_pages = max(
            1,
            (len(filtered) + page_size - 1) // page_size
        )

        current_page = min(
            max(
                int(st.session_state.get("market_page", 1)),
                1
            ),
            total_pages
        )

        st.session_state["market_page"] = current_page

        start_index = (current_page - 1) * page_size

        end_index = min(
            start_index + page_size,
            len(filtered)
        )

        page_data = filtered.iloc[
            start_index:end_index
        ]

        # PRODUCT CARDS

        for row_start in range(0, len(page_data), 3):

            product_cols = st.columns(3, gap="medium")

            batch = page_data.iloc[
                row_start:row_start + 3
            ]

            for col, (_, item) in zip(
                product_cols,
                batch.iterrows()
            ):

                with col:

                    product_raw = safe_text(
                        item.get("product"),
                        "Komoditas",
                    )

                    product_name = escape(product_raw)

                    variety = escape(
                        safe_text(item.get("variety"))
                    )

                    area = escape(
                        safe_text(item.get("area"))
                    )

                    grade = escape(
                        safe_text(item.get("grade"))
                    )

                    available_date = escape(
                        safe_text(item.get("available_date"))
                    )

                    price = rupiah(
                        item.get("price_per_kg")
                    )

                    quantity = item.get("quantity_kg")

                    try:

                        quantity_number = float(quantity)

                        if pd.isna(quantity_number):

                            quantity_text = "—"

                        else:

                            quantity_text = (
                                f"{quantity_number:,.0f}"
                                .replace(",", ".")
                            )

                    except (TypeError, ValueError):

                        quantity_text = safe_text(quantity)

                    image_url = product_image(product_raw)
                    fallback_url = product_image_fallback(product_raw)

                    html(f"""
                    <div class="market-card">

                        <div
                            class="market-card-image"
                            style="
                                background-image:
                                url('{image_url}'),
                                url('{fallback_url}');
                            "
                            role="img"
                            aria-label="{product_name}"
                        ></div>

                        <div class="market-card-content">

                            <div class="market-card-label">
                                HASIL PANEN
                            </div>

                            <div class="market-card-title">
                                {product_name}
                            </div>

                            <div class="market-card-variety">
                                Varietas: {variety}
                            </div>

                            <div class="market-card-price-label">
                                Harga penawaran per kg
                            </div>

                            <div class="market-card-price">
                                {price}
                            </div>

                            <div class="market-card-detail">
                                📍 <b>Lokasi:</b> {area}<br>
                                📦 <b>Stok:</b> {quantity_text} kg<br>
                                ⭐ <b>Kualitas:</b> {grade}
                            </div>

                            <div class="market-card-date">
                                Tersedia: {available_date}
                            </div>

                        </div>

                    </div>
                    """)

        # PAGINATION

        nav_left, nav_info, nav_right = st.columns([1, 2, 1])

        with nav_left:

            if st.button(
                "← Sebelumnya",
                key="market_prev",
                disabled=current_page <= 1,
                use_container_width=True,
            ):

                st.session_state["market_page"] = current_page - 1
                st.rerun()

        with nav_info:

            st.markdown(
                f"""
                <div style="
                    text-align:center;
                    padding-top:8px;
                    color:#718078;
                    font-size:13px;
                ">

                    Halaman <b>{current_page}</b>
                    dari <b>{total_pages}</b>

                    <br>

                    Menampilkan {start_index + 1}–{end_index}
                    dari {len(filtered)} produk

                </div>
                """,
                unsafe_allow_html=True,
            )

        with nav_right:

            if st.button(
                "Berikutnya →",
                key="market_next",
                disabled=current_page >= total_pages,
                use_container_width=True,
            ):

                st.session_state["market_page"] = current_page + 1
                st.rerun()

    # FULL LISTING DATA

    with st.expander("Lihat data listing lengkap"):

        st.caption(
            "Data mengikuti filter komoditas, wilayah, grade, dan pencarian."
        )

        st.dataframe(
            filtered,
            use_container_width=True,
        )


# =========================================================
# MARKET INSIGHT
# =========================================================

def render_market_insight(data):

    html("""
    <div class="section">

        <div class="eyebrow">
            Market intelligence
        </div>

        <div class="section-title">
            Understand the market.<br>
            Make better decisions.
        </div>

        <p class="section-copy">
            Analisis harga komoditas berdasarkan data pasar
            untuk memahami kondisi dan pergerakan harga.
        </p>

    </div>
    """)

    market = data.get(
        "market",
        pd.DataFrame()
    ).copy()

    if market.empty:

        st.info("Data harga pasar belum tersedia.")
        return

    product_candidates = [
        "product",
        "commodity",
        "komoditas",
        "nama_komoditas",
    ]

    price_candidates = [
        "price_per_kg",
        "market_price",
        "price",
        "harga",
        "harga_per_kg",
        "avg_price",
    ]

    date_candidates = [
        "date",
        "price_date",
        "tanggal",
        "record_date",
    ]

    product_col = next(
        (
            column for column in product_candidates
            if column in market.columns
        ),
        None,
    )

    price_col = next(
        (
            column for column in price_candidates
            if column in market.columns
        ),
        None,
    )

    date_col = next(
        (
            column for column in date_candidates
            if column in market.columns
        ),
        None,
    )

    # FIND NUMERIC PRICE COLUMN

    if price_col is None:

        numeric_cols = market.select_dtypes(
            include="number"
        ).columns.tolist()

        excluded = {
            "id",
            "year",
            "month",
            "day",
        }

        numeric_cols = [
            column
            for column in numeric_cols
            if column.lower() not in excluded
        ]

        if numeric_cols:
            price_col = numeric_cols[0]

    if price_col is None:

        st.warning(
            "Kolom harga numerik belum dapat dikenali."
        )

        st.dataframe(
            market,
            width="stretch",
            hide_index=True,
        )

        return

    market[price_col] = pd.to_numeric(
        market[price_col],
        errors="coerce",
    )

    valid_prices = market.dropna(
        subset=[price_col]
    ).copy()

    if valid_prices.empty:

        st.warning(
            "Belum ada data harga numerik yang dapat dianalisis."
        )

        return

    # PRODUCT FILTER

    if product_col:

        product_options = sorted(
            valid_prices[product_col]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected = st.selectbox(
            "Pilih komoditas",
            ["Semua komoditas"] + product_options,
            key="insight_product",
        )

        if selected != "Semua komoditas":

            valid_prices = valid_prices[
                valid_prices[product_col].astype(str) == selected
            ]

    if valid_prices.empty:

        st.info(
            "Tidak ada data untuk komoditas tersebut."
        )

        return

    # METRICS

    average_price = valid_prices[price_col].mean()
    min_price = valid_prices[price_col].min()
    max_price = valid_prices[price_col].max()

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Rata-rata harga",
        rupiah(average_price),
    )

    m2.metric(
        "Harga terendah",
        rupiah(min_price),
    )

    m3.metric(
        "Harga tertinggi",
        rupiah(max_price),
    )

    # CHART

    st.markdown("### Pergerakan dan perbandingan harga")

    chart_data = valid_prices.copy()

    if date_col and date_col in chart_data.columns:

        chart_data[date_col] = pd.to_datetime(
            chart_data[date_col],
            errors="coerce",
        )

        dated = chart_data.dropna(
            subset=[date_col]
        )

    else:

        dated = pd.DataFrame()

    if not dated.empty:

        trend = (
            dated.groupby(date_col, as_index=False)[price_col]
            .mean()
            .sort_values(date_col)
        )

        chart = (
            alt.Chart(trend)
            .mark_line(point=True)
            .encode(
                x=alt.X(
                    f"{date_col}:T",
                    title="Tanggal",
                ),
                y=alt.Y(
                    f"{price_col}:Q",
                    title="Harga (Rp/kg)",
                    axis=alt.Axis(format=",.0f"),
                ),
                tooltip=[
                    alt.Tooltip(
                        f"{date_col}:T",
                        title="Tanggal",
                    ),
                    alt.Tooltip(
                        f"{price_col}:Q",
                        title="Harga",
                        format=",.0f",
                    ),
                ],
            )
            .properties(height=340)
        )

        st.altair_chart(
            chart,
            use_container_width=True,
        )

    elif product_col:

        comparison = (
            chart_data.groupby(
                product_col,
                as_index=False
            )[price_col]
            .mean()
            .sort_values(price_col, ascending=False)
            .head(15)
        )

        chart = (
            alt.Chart(comparison)
            .mark_bar(cornerRadiusEnd=4)
            .encode(
                x=alt.X(
                    f"{price_col}:Q",
                    title="Rata-rata harga",
                    axis=alt.Axis(format=",.0f"),
                ),
                y=alt.Y(
                    f"{product_col}:N",
                    sort="-x",
                    title="Komoditas",
                ),
                tooltip=[
                    alt.Tooltip(
                        f"{product_col}:N",
                        title="Komoditas",
                    ),
                    alt.Tooltip(
                        f"{price_col}:Q",
                        title="Harga",
                        format=",.0f",
                    ),
                ],
            )
            .properties(
                height=max(260, 28 * len(comparison))
            )
        )

        st.altair_chart(
            chart,
            use_container_width=True,
        )

    else:

        st.caption(
            "Kolom tanggal atau komoditas tidak ditemukan."
        )

    with st.expander("Lihat data harga pasar"):

        st.dataframe(
            valid_prices,
            width="stretch",
            hide_index=True,
        )


# =========================================================
# FARMER FORM
# =========================================================

def render_farmer_form():

    html("""
    <div class="section">

        <div class="eyebrow">
            For farmers
        </div>

        <div class="section-title">
            Bring your harvest<br>
            to a wider market.
        </div>

        <p class="section-copy">
            Masukkan informasi hasil panen untuk menjadi konteks
            analisis harga dan peluang buyer.
        </p>

    </div>
    """)

    data = st.session_state.get("platform_data")

    if data is None:

        st.info("Data platform belum tersedia.")
        return

    listings = data["listings"].copy()

    for column in ["product", "area", "grade"]:

        if column not in listings.columns:
            listings[column] = None

    products = sorted(
        listings["product"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    ) or ["Belum tersedia"]

    areas = sorted(
        listings["area"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    ) or ["Belum tersedia"]

    grades = sorted(
        listings["grade"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    ) or ["Belum tersedia"]

    with st.form("farmer_harvest_form"):

        a, b = st.columns(2)

        with a:

            product = st.selectbox(
                "Komoditas",
                products,
            )

            area = st.selectbox(
                "Wilayah",
                areas,
            )

            quantity = st.number_input(
                "Jumlah panen (kg)",
                min_value=1,
                value=500,
                step=50,
            )

        with b:

            grade = st.selectbox(
                "Grade",
                grades,
            )

            price = st.number_input(
                "Harga yang diharapkan (Rp/kg)",
                min_value=0,
                value=10000,
                step=500,
            )

            available = st.date_input(
                "Tanggal tersedia",
                value=date.today(),
            )

        submitted = st.form_submit_button(
            "Simpan input simulasi",
            type="primary",
        )

    if submitted:

        st.session_state["input_petani"] = {
            "produk": product,
            "wilayah": area,
            "jumlah_kg": int(quantity),
            "grade": grade,
            "harga_per_kg": int(price),
            "tanggal_tersedia": available,
        }

        st.success(
            "Input simulasi berhasil disimpan untuk sesi ini."
        )

        st.json(
            st.session_state["input_petani"]
        )


# =========================================================
# MEMBER MODULES
# =========================================================

def render_member_module(page, input_petani):

    mapping = {

        "Harga Wajar": (
            "src.tab_harga",
            "Anggota 2",
        ),

        "Segmen Buyer": (
            "src.tab_buyer",
            "Anggota 2",
        ),

        "Peluang Deal": (
            "src.tab_deal",
            "Anggota 3",
        ),

        "Chatbot RAG": (
            "src.tab_chatbot",
            "Anggota 4",
        ),

    }

    module_name, owner = mapping[page]

    html(f"""
    <div class="section">

        <div class="eyebrow">
            TaniLink platform module
        </div>

        <div class="section-title">
            {escape(page)}
        </div>

        <p class="section-copy">
            Modul analitik TaniLink untuk membantu proses
            pengambilan keputusan.
        </p>

    </div>
    """)

    try:

        module = importlib.import_module(module_name)

        fn = getattr(
            module,
            "render_tab"
        )

    except (ImportError, AttributeError) as exc:

        st.warning(
            f"Modul {page} belum tersambung. "
            f"Menunggu implementasi {owner}: "
            f"{module_name}.render_tab(input_petani). "
            f"Detail: {exc}"
        )

        return

    fn(input_petani)


# =========================================================
# FOOTER
# =========================================================

def render_footer():

    html("""
    <div class="footer">

        <div>

            <b style="color:#245B43">
                TaniLink
            </b>

            · Connecting Agriculture to Opportunity

        </div>

        <div>
            © 2026 TaniLink · Prototype demonstration · Synthetic data
        </div>

    </div>
    """)


# =========================================================
# MAIN APP
# =========================================================

def main():

    # APPLY CSS

    html(CSS)

    # LOAD DATA

    try:

        data = load_data()

    except Exception as exc:

        st.error(
            "Data TaniLink belum dapat dimuat."
        )

        st.exception(exc)

        st.stop()

    st.session_state["platform_data"] = data

    # HEADER

    render_brand()

    # NAVIGATION

    pages = [
        "Home",
        "Marketplace",
        "Market Insight",
        "For Farmers",
        "Harga Wajar",
        "Segmen Buyer",
        "Peluang Deal",
        "Chatbot RAG",
    ]

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Home"

    if st.session_state["current_page"] not in pages:
        st.session_state["current_page"] = "Home"

    nav_cols = st.columns(8, gap="small")

    for i, page in enumerate(pages):

        with nav_cols[i]:

            if st.button(
                page,
                key=f"nav_button_{i}",
                type=(
                    "primary"
                    if st.session_state["current_page"] == page
                    else "secondary"
                ),
                use_container_width=True,
            ):

                st.session_state["current_page"] = page
                st.rerun()

    current = st.session_state["current_page"]

    # FARMER INPUT

    input_petani = st.session_state.get(
        "input_petani",
        {
            "produk": "",
            "wilayah": "",
            "jumlah_kg": 0,
            "grade": "",
            "harga_per_kg": 0,
            "tanggal_tersedia": date.today(),
        }
    )

    # =====================================================
    # HOME
    # =====================================================

    if current == "Home":

        render_hero()

        render_categories(data)

        render_featured_products(data)

        render_stats(data)

        render_home_cta()

    # =====================================================
    # MARKETPLACE
    # =====================================================

    elif current == "Marketplace":

        render_marketplace(data)

    # =====================================================
    # MARKET INSIGHT
    # =====================================================

    elif current == "Market Insight":

        render_market_insight(data)

    # =====================================================
    # FARMER PAGE
    # =====================================================

    elif current == "For Farmers":

        render_farmer_form()

    # =====================================================
    # MEMBER MODULES
    # =====================================================

    else:

        render_member_module(
            current,
            input_petani,
        )

    # FOOTER

    render_footer()


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    main()
