"""
TaniLink - Asisten pemasaran panen untuk petani (POV petani).

Run:
    streamlit run app.py

CSV di data/processed:
    listings_clean.csv, buyer_requests_clean.csv, interactions_clean.csv,
    market_prices_clean.csv, suppliers_clean.csv

Modul anggota (opsional). Jika file ada, otomatis dipakai menggantikan preview:
    src.tab_harga.render_tab(input_petani)    -> halaman Harga Pasar (tambahan)
    src.tab_buyer.render_tab(input_petani)    -> halaman Segmen Buyer
    src.tab_deal.render_tab(input_petani)     -> halaman Peluang Deal
    src.tab_chatbot.render_tab(input_petani)  -> halaman Asisten
"""

from datetime import date
from html import escape
from pathlib import Path
import importlib
import textwrap

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="TaniLink | Connecting Agriculture",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Palet TaniLink
DARK, GREEN, SAGE, GOLD, MINT = "#153A2D", "#245B43", "#8FA895", "#D8B56D", "#EAF2EB"
CHART_RANGE = [GREEN, GOLD, SAGE, DARK, "#B9C7BC"]


# =========================================================
# IMAGES
# =========================================================

IMAGE_FARM = (
    "https://images.unsplash.com/photo-1500382017468-9049fed747ef"
    "?auto=format&fit=crop&w=1800&q=90"
)


def unsplash(photo_id):
    return f"https://images.unsplash.com/{photo_id}?auto=format&fit=crop&w=1200&q=85"


# Gabah kering / padi yang masih memiliki kulit.
IMAGE_GABAH = "https://greenboiler.vn/vnt_upload/news/05_2025/hat_lua.jpg"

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

IMAGE_RICE = unsplash("photo-1586201375761-83865001e31c")
IMAGE_CORN = unsplash("photo-1551754655-cd27e38d2076")
IMAGE_TOMATO = unsplash("photo-1546094096-0df4bcaaa337")
IMAGE_VEGETABLE = unsplash("photo-1540420773420-3366772f4999")
IMAGE_FRUIT = unsplash("photo-1619566636858-adf3ef46400b")
IMAGE_PLANTATION = unsplash("photo-1500382017468-9049fed747ef")
IMAGE_CARROT = unsplash("photo-1757332914679-0906a57881e1")
IMAGE_POTATO = unsplash("photo-1673533548476-2674de9560e7")


def product_image(product):
    name = str(product or "").lower()

    rules = [
        (["gabah", "paddy"], IMAGE_GABAH),
        (["cabai", "cabe", "chili", "chilli", "pepper"], IMAGE_CHILI),
        (["bawang merah", "shallot", "red onion"], IMAGE_SHALLOT),
        (["bawang putih", "garlic"], IMAGE_GARLIC),
        (["beras", "rice"], IMAGE_RICE),
        (["jagung", "corn"], IMAGE_CORN),
        (["tomat", "tomato"], IMAGE_TOMATO),
        (["wortel", "carrot"], IMAGE_CARROT),
        (["kentang", "potato"], IMAGE_POTATO),
        (["mangga", "mango", "jeruk", "orange", "apel", "apple", "pisang",
          "banana", "semangka", "melon", "pepaya", "nanas", "anggur",
          "buah", "fruit"], IMAGE_FRUIT),
        (["kubis", "kol", "cabbage", "terong", "eggplant", "bayam",
          "kangkung", "sawi", "selada", "brokoli", "sayur", "vegetable",
          "spinach", "lettuce"], IMAGE_VEGETABLE),
        (["kopi", "coffee", "kakao", "cocoa", "teh", "tea", "karet",
          "kelapa", "cengkeh", "vanili", "lada"], IMAGE_PLANTATION),
        (["jahe", "kunyit", "lengkuas", "kencur", "temulawak", "rempah"], IMAGE_PLANTATION),
    ]

    for keywords, image in rules:
        if any(k in name for k in keywords):
            return image

    return IMAGE_FARM


CATEGORY_KEYWORDS = {
    "Sayuran": ["cabai", "cabe", "bawang", "tomat", "kentang", "wortel", "kubis",
                "kol", "terong", "bayam", "kangkung", "sawi", "selada", "brokoli", "sayur"],
    "Buah-buahan": ["mangga", "jeruk", "apel", "pisang", "buah", "semangka",
                    "melon", "pepaya", "nanas", "anggur"],
    "Beras & Padi": ["gabah", "padi", "beras", "rice", "paddy"],
    "Palawija": ["jagung", "kedelai", "kacang", "singkong", "ubi"],
    "Perkebunan": ["kopi", "kakao", "teh", "karet", "kelapa", "cengkeh", "vanili", "lada"],
    "Rempah & Herbal": ["jahe", "kunyit", "lengkuas", "kencur", "temulawak", "rempah"],
}

CATEGORY_IMAGES = {
    "Sayuran": IMAGE_VEGETABLE,
    "Buah-buahan": IMAGE_FRUIT,
    "Beras & Padi": IMAGE_GABAH,
    "Palawija": IMAGE_CORN,
    "Perkebunan": IMAGE_PLANTATION,
    "Rempah & Herbal": IMAGE_PLANTATION,
}


# =========================================================
# STYLE
# =========================================================

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --dark: #153A2D;
    --green: #245B43;
    --mint: #EAF2EB;
    --gold: #D8B56D;
    --cream: #F7F8F3;
    --text: #46564B;
    --line: #E5EAE5;
    --white: #FFFFFF;
}

html { scroll-behavior: smooth; }
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; color: var(--text); }
.section-anchor { scroll-margin-top: 18px; }
.stApp { background: var(--cream); }
[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"], footer { visibility: hidden; }
.block-container { max-width: 1280px; padding: 1rem 1rem 1rem 1rem !important; }

h1, h2, h3, h4 {
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -.03em;
    color: var(--dark) !important;
    font-weight: 800 !important;
}
p { line-height: 1.7; }

/* ---------- Unified Header (Brand + Navbar) ---------- */
.st-key-header_bar {
    background: var(--dark) !important;
    border-bottom: 3px solid var(--gold) !important;
    border-radius: 12px !important;
    padding: 12px 22px !important;
    margin: 0 0 16px !important;
    box-shadow: 0 8px 22px rgba(21,58,45,.12);
}
.st-key-header_bar > div[data-testid="stHorizontalBlock"] {
    align-items: center !important;
    gap: 1rem !important;
}
.st-key-header_bar .brand { display: flex; align-items: center; gap: 11px; padding: 2px 0; }
.st-key-header_bar .brand-icon {
    width: 40px; height: 40px; border-radius: 50%; background: white; color: var(--green);
    display: flex; align-items: center; justify-content: center; font-size: 20px; flex-shrink: 0;
}
.st-key-header_bar .brand-title { font-family: 'Manrope'; font-weight: 800; color: white; font-size: 20px; line-height: 1; }
.st-key-header_bar .brand-sub {
    font-size: 9px; color: #C4D6CA; letter-spacing: .14em;
    text-transform: uppercase; margin-top: 4px;
}
[data-testid="stAppViewContainer"] .st-key-header_bar [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap; gap: .38rem;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="secondary"],
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-secondary"] {
    background-color: rgba(255,255,255,.12) !important;
    color: #F4F8F5 !important;
    border: 1px solid rgba(255,255,255,.22) !important;
    font-size: 12px !important;
    padding: 0 8px !important;
    height: 38px !important;
    min-height: 38px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="secondary"] p,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-secondary"] p {
    color: #F4F8F5 !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="secondary"]:hover,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-secondary"]:hover {
    background-color: rgba(255,255,255,.24) !important;
    color: #FFFFFF !important;
    border-color: rgba(255,255,255,.55) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18) !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="secondary"]:hover p,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-secondary"]:hover p {
    color: #FFFFFF !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="primary"],
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-primary"] {
    background-color: var(--gold) !important;
    color: var(--dark) !important;
    border: 1px solid var(--gold) !important;
    font-size: 12px !important;
    padding: 0 8px !important;
    height: 38px !important;
    min-height: 38px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="primary"] p,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-primary"] p {
    color: var(--dark) !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="primary"]:hover,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-primary"]:hover {
    background-color: #E6C983 !important;
    border-color: #E6C983 !important;
    color: var(--dark) !important;
    box-shadow: 0 4px 14px rgba(216, 181, 109, 0.35) !important;
}
[data-testid="stAppViewContainer"] .st-key-header_bar button[kind="primary"]:hover p,
[data-testid="stAppViewContainer"] .st-key-header_bar button[data-testid="stBaseButton-primary"]:hover p {
    color: var(--dark) !important;
}

/* ---------- Navigation (wrap di HP) ---------- */
.stButton button, .stFormSubmitButton button {
    border-radius: 6px !important; font-weight: 700 !important; font-size: 12px !important;
    padding: 11px 10px !important; min-height: 39px;
    background: white !important; color: var(--dark) !important;
    border: 1px solid var(--line) !important; transition: all .2s ease !important;
}
.stButton button:hover {
    border-color: var(--green) !important; color: var(--green) !important;
    background: var(--mint) !important;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"],
.stFormSubmitButton button[kind="primaryFormSubmit"] {
    background: var(--green) !important; color: white !important; border-color: var(--green) !important;
}

/* ---------- Hero ---------- */
.hero {
    min-height: 365px; border-radius: 12px; overflow: hidden; position: relative;
    display: flex; align-items: center;
    background-image:
        linear-gradient(90deg, rgba(9,31,23,.84) 0%, rgba(9,31,23,.57) 48%, rgba(9,31,23,.12) 100%),
        url('https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1800&q=85');
    background-size: cover; background-position: center 52%;
}
.hero-inner { padding: 32px 6%; max-width: 820px; color: white; }
.hero-kicker {
    display: inline-block; padding: 6px 12px; border: 1px solid rgba(255,255,255,.35);
    border-radius: 30px; background: rgba(255,255,255,.10); font-size: 10px;
    letter-spacing: .18em; font-weight: 800; text-transform: uppercase; color: #D7E8D9;
}
.hero h1 {
    font-size: clamp(28px, 3.6vw, 44px) !important; line-height: 1.12;
    color: white !important; margin-top: 12px; margin-bottom: 12px;
}
.hero-copy { font-size: 13.5px; line-height: 1.65; color: #E5EEE7; max-width: 570px; }
.hero-tag {
    display: inline-block; margin-top: 14px; padding: 6px 11px;
    border: 1px solid rgba(255,255,255,.35); background: rgba(255,255,255,.10);
    color: white; font-size: 10px; letter-spacing: .08em; text-transform: uppercase;
}

/* ---------- Section ---------- */
.section { padding: 18px 0 12px 0; }
.section-divider { border-top: 1px solid #DCE5DD; margin: 34px 0 10px 0; }
.eyebrow {
    font-size: 10px; font-weight: 800; color: var(--green); text-transform: uppercase;
    letter-spacing: .2em; margin-bottom: 12px;
}
.section-title {
    font-family: 'Manrope'; font-size: 32px; line-height: 1.2; font-weight: 800;
    color: var(--dark); letter-spacing: -.045em;
}
.category-grid-title {
    font-family: 'Manrope'; font-size: 27px; font-weight: 800; color: var(--dark);
    margin-bottom: 10px; letter-spacing: -.04em;
}
.section-copy { font-size: 13px; line-height: 1.9; color: #68776E; max-width: 650px; }

[class*="st-key-sec_"] {
    background: #fff; border: 1px solid var(--line) !important;
    border-radius: 14px !important; padding: 1.2rem 1.4rem !important;
    box-shadow: 0 6px 20px rgba(21,58,45,.05);
}

/* ---------- Category ---------- */
.category-card {
    height: 155px; border-radius: 9px; overflow: hidden; position: relative;
    background-size: cover; background-position: center; display: flex;
    align-items: flex-end; padding: 14px; box-shadow: 0 4px 15px rgba(0,0,0,.09);
    transition: transform .2s ease;
}
.category-card:hover { transform: translateY(-5px); }
.category-card-title {
    color: white; font-family: 'Manrope'; font-size: 15px; font-weight: 800;
    text-shadow: 0 2px 7px rgba(0,0,0,.4);
}
.category-card-count { color: white; font-size: 10px; margin-top: 3px; }

/* ---------- Featured ---------- */
.featured-card {
    background: white; border: 1px solid #E7EBE6; border-radius: 9px; overflow: hidden;
    margin-bottom: 18px; box-shadow: 0 4px 15px rgba(21,58,45,.05);
    transition: transform .2s ease, box-shadow .2s ease;
}
.featured-card:hover { transform: translateY(-4px); box-shadow: 0 10px 22px rgba(21,58,45,.10); }
.home-preview-card {
    background: #FFFFFF; border: 1px solid #E2EAE3; border-top: 3px solid var(--green);
    border-radius: 10px; padding: 16px 18px; margin-bottom: 14px;
    box-shadow: 0 4px 15px rgba(21,58,45,.05);
    transition: transform .2s ease, box-shadow .2s ease;
    min-height: 148px; display: flex; flex-direction: column; justify-content: space-between;
}
.home-preview-card.gold { border-top-color: var(--gold); }
.home-preview-card:hover { transform: translateY(-4px); box-shadow: 0 10px 22px rgba(21,58,45,.10); }
.hpc-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 8px; }
.hpc-title { font-family: 'Manrope'; font-size: 16px; font-weight: 800; color: var(--dark); line-height: 1.25; }
.hpc-pill {
    background: var(--mint); color: var(--green); border-radius: 999px;
    padding: 3px 9px; font-size: 10px; font-weight: 700; white-space: nowrap;
}
.hpc-sub { font-size: 12px; color: #66766B; margin-bottom: 8px; }
.hpc-metric { font-family: 'Manrope'; font-size: 19px; font-weight: 800; color: var(--green); }
.hpc-foot {
    border-top: 1px solid #E8EDE8; margin-top: 10px; padding-top: 9px;
    font-size: 11px; color: #5B6C61; line-height: 1.5;
}
.st-key-ask_card_0,
.st-key-ask_card_1,
.st-key-ask_card_2 {
    cursor: pointer !important;
    background: #FFFFFF !important;
    border: 1px solid #E2EAE3 !important;
    border-top: 3px solid var(--green) !important;
    border-radius: 10px !important;
    padding: 16px 18px 14px !important;
    box-shadow: 0 4px 15px rgba(21,58,45,.05) !important;
    transition: transform .2s ease, box-shadow .2s ease !important;
}
.st-key-ask_card_0:hover,
.st-key-ask_card_1:hover,
.st-key-ask_card_2:hover {
    transform: translateY(-4px);
    box-shadow: 0 10px 22px rgba(21,58,45,.10) !important;
}
.st-key-ask_card_0:hover button,
.st-key-ask_card_1:hover button,
.st-key-ask_card_2:hover button {
    background: var(--mint) !important;
    border-color: var(--green) !important;
    color: var(--green) !important;
}
.featured-image { width: 100%; height: 175px; background-size: cover; background-position: center; background-color: #EAF2EB; }
.featured-content { padding: 15px 17px 18px; }
.featured-name { font-family: 'Manrope'; font-size: 16px; font-weight: 800; color: var(--dark); margin-bottom: 5px; }
.featured-location { font-size: 10px; color: #829087; margin-bottom: 12px; }
.featured-price { font-size: 19px; font-weight: 800; color: var(--green); }
.featured-info {
    border-top: 1px solid #E8EDE8; margin-top: 12px; padding-top: 10px;
    font-size: 10px; color: #718078; line-height: 1.9;
}

/* ---------- Stats ---------- */
.stats-band {
    display: grid; grid-template-columns: repeat(4, 1fr); background: var(--dark);
    color: white; padding: 12px 18px; margin-top: 12px; border-radius: 10px;
}
.stat { padding: 4px 16px; border-right: 1px solid rgba(255,255,255,.17); }
.stat:last-child { border: 0; }
.stat-number { font-family: 'Manrope'; font-size: 26px; font-weight: 800; color: white; line-height: 1.15; }
.stat-label { font-size: 11px; color: #C4D6CA; margin-top: 2px; }
.stats-note {
    padding: 6px 14px; background: #F5F8F5; border: 1px solid #E8EEE8; border-top: 0;
    color: #718078; font-size: 10px; text-align: right; border-radius: 0 0 10px 10px;
}
.overview-jumps {
    display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
    margin: 14px 0 0;
}
.overview-jump-btn {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 7px 14px; border-radius: 999px;
    background: #FFFFFF; border: 1px solid #D5E2D7;
    color: #245B43 !important; text-decoration: none !important;
    font-size: 12px; font-weight: 700;
    box-shadow: 0 2px 8px rgba(21,58,45,.04);
    transition: transform .18s ease, background-color .18s ease, color .18s ease, box-shadow .18s ease;
}
.overview-jump-btn:hover {
    background: #245B43; border-color: #245B43; color: #FFFFFF !important;
    transform: translateY(-2px);
    box-shadow: 0 6px 14px rgba(21,58,45,.16);
}

/* ---------- CTA ---------- */
.home-cta {
    background: linear-gradient(110deg, #153A2D, #2E684A); border-radius: 8px;
    padding: 42px 5%; margin-top: 48px;
}
.home-cta .eyebrow { color: var(--gold); }
.home-cta h2 { color: white !important; font-size: 30px !important; margin-bottom: 10px; }
.home-cta p { color: #D8E5DA; font-size: 13px; max-width: 550px; }

/* ---------- Metrics ---------- */
div[data-testid="stMetric"] {
    background: var(--cream); border: 1px solid var(--line); padding: 14px 16px; border-radius: 12px;
}
div[data-testid="stMetricValue"] { color: var(--dark); font-family: 'Manrope'; font-weight: 800; }
/* ---------- Tabel TaniLink: header hijau, isi krem ---------- */
[data-testid="stDataFrame"] {
    border: 1px solid #D8E2D5 !important;
    border-radius: 10px !important;
    overflow: hidden !important;
    background: #F5F1E7 !important;

    /* Palet Glide Data Grid milik Streamlit */
    --gdg-bg-cell: #F5F1E7;
    --gdg-bg-cell-medium: #EEE8D9;
    --gdg-bg-cell-light: #FAF7EF;
    --gdg-bg-header: #245B43;
    --gdg-bg-header-hover: #1D4D38;
    --gdg-bg-header-has-focus: #1D4D38;
    --gdg-text-dark: #263B30;
    --gdg-text-medium: #46564B;
    --gdg-text-light: #647568;
    --gdg-text-header: #FFFFFF;
    --gdg-border-color: #D8E2D5;
    --gdg-horizontal-border-color: #D8E2D5;
    --gdg-accent-color: #D8B56D;
    --gdg-header-font-style: 600 12px 'DM Sans', sans-serif;
    --gdg-font-style: 12px 'DM Sans', sans-serif;
}

[data-testid="stDataFrame"] [class*="glideDataEditor"],
[data-testid="stDataFrame"] canvas {
    color-scheme: light !important;
}

/* ---------- Widget Light Mode (selaras tema krem & hijau TaniLink) ---------- */
[data-testid="stAppViewContainer"] [data-baseweb="select"] > div,
[data-testid="stAppViewContainer"] [data-baseweb="input"] > div,
[data-testid="stAppViewContainer"] [data-baseweb="base-input"] {
    background-color: #FFFFFF !important;
    border-color: #C9D8CC !important;
    color: #1F3328 !important;
}
[data-testid="stAppViewContainer"] [data-baseweb="select"] span {
    color: #1F3328 !important;
}
[data-testid="stAppViewContainer"] [data-baseweb="input"] input {
    color: #1F3328 !important;
    -webkit-text-fill-color: #1F3328 !important;
}
[data-testid="stAppViewContainer"] [data-baseweb="select"] svg {
    fill: #245B43 !important;
}
div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] li {
    background-color: #FFFFFF !important;
    color: #1F3328 !important;
}
div[data-baseweb="popover"] li:hover {
    background-color: #EAF2EB !important;
}
[data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #D8E2D5 !important;
    border-radius: 10px !important;
}
[data-testid="stExpander"] summary {
    color: #245B43 !important;
}

/* ---------- Tombol Interaktif (Hover Animation) ---------- */
[data-testid="stAppViewContainer"] button[kind="primary"],
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-primary"],
[data-testid="stAppViewContainer"] button[kind="secondary"],
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-secondary"] {
    transition: transform .18s ease, box-shadow .18s ease, background-color .18s ease, border-color .18s ease !important;
}
[data-testid="stAppViewContainer"] button[kind="primary"]:hover,
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-primary"]:hover {
    background-color: #1A4532 !important;
    border-color: #1A4532 !important;
    transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(21, 58, 45, 0.24) !important;
}
[data-testid="stAppViewContainer"] button[kind="secondary"]:hover,
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-secondary"]:hover {
    background-color: #EAF2EB !important;
    border-color: #245B43 !important;
    color: #153A2D !important;
    transform: translateY(-2px);
    box-shadow: 0 6px 14px rgba(21, 58, 45, 0.12) !important;
}
[data-testid="stAppViewContainer"] button[kind="primary"]:active,
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-primary"]:active,
[data-testid="stAppViewContainer"] button[kind="secondary"]:active,
[data-testid="stAppViewContainer"] button[data-testid="stBaseButton-secondary"]:active {
    transform: translateY(0px);
    box-shadow: 0 2px 6px rgba(21, 58, 45, 0.16) !important;
}

/* ---------- Footer ---------- */
.footer {
    margin-top: 44px; padding: 18px 22px;
    background: var(--dark); border-top: 3px solid var(--gold);
    border-radius: 10px;
    display: flex; justify-content: space-between; align-items: center;
    gap: 15px; flex-wrap: wrap;
    color: #C4D6CA; font-size: 11px;
}

/* ---------- Mobile ---------- */
@media (max-width: 850px) {
    .block-container { padding: 0 .8rem 2rem .8rem; }
    .brandbar { padding: 8px 14px; min-height: 56px; }
    .st-key-nav [data-testid="stColumn"],
    .st-key-nav [data-testid="column"] {
        min-width: calc(33.333% - .4rem) !important;
        flex: 1 1 calc(33.333% - .4rem) !important;
        width: auto !important;
    }
    .hero { min-height: 380px; }
    .hero-inner { padding: 36px 6%; }
    .hero-copy { font-size: 13px; }
    .section { padding-top: 30px; }
    .section-title { font-size: 26px; }
    .category-grid-title { font-size: 22px; }
    .category-card { height: 120px; }
    .featured-image { height: 150px; }
    .stats-band { grid-template-columns: repeat(2, 1fr); gap: 16px; padding: 22px 14px; }
    .stat { padding: 6px 12px; }
    .stat:nth-child(2) { border: 0; }
    .stat-number { font-size: 28px; }
    [class*="st-key-sec_"] { padding: .9rem .8rem !important; }
    .home-cta { padding: 30px 6%; }
    .home-cta h2 { font-size: 24px !important; }
}

/* =========================================
   INPUT HASIL PANEN - TANILINK
   ========================================= */

/* Semua input */
.st-key-sec_input input,
.st-key-sec_input textarea {
    background-color: #FFFFFF !important;
    color: #263B30 !important;
    -webkit-text-fill-color: #263B30 !important;
    color-scheme: light !important;
    border-color: #8FA895 !important;
}



/* =========================================
   FIX DROPDOWN DAN NUMBER INPUT
   TANILINK - LIGHT MODE CONSISTENT
========================================= */

/* DROPDOWN */
.st-key-sec_input [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #8FA895 !important;
    color-scheme: light !important;
}

/* Tulisan pilihan dropdown */
.st-key-sec_input [data-baseweb="select"] input,
.st-key-sec_input [data-baseweb="select"] span {
    color: #263B30 !important;
    -webkit-text-fill-color: #263B30 !important;
}

/* Tombol indikator panah dropdown */
.st-key-sec_input [data-baseweb="select"] > div > div:last-child {
    background-color: #245B43 !important;
    border-left: 1px solid #245B43 !important;
    border-radius: 0 6px 6px 0 !important;
}

/* Ikon panah */
.st-key-sec_input [data-baseweb="select"] svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    stroke: #FFFFFF !important;
}

/* Hover dropdown */
.st-key-sec_input [data-baseweb="select"] > div > div:last-child:hover {
    background-color: #153A2D !important;
}

/* NUMBER INPUT */
.st-key-sec_input [data-testid="stNumberInput"] input {
    background-color: #FFFFFF !important;
    color: #263B30 !important;
    -webkit-text-fill-color: #263B30 !important;
    color-scheme: light !important;
    border-color: #8FA895 !important;
}

/* Tombol + dan - */
.st-key-sec_input [data-testid="stNumberInput"] button {
    background-color: #245B43 !important;
    color: #FFFFFF !important;
    border: 1px solid #245B43 !important;
    box-shadow: none !important;
}

/* Ikon + dan - */
.st-key-sec_input [data-testid="stNumberInput"] button svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    stroke: #FFFFFF !important;
}

/* Hover tombol + dan - */
.st-key-sec_input [data-testid="stNumberInput"] button:hover {
    background-color: #153A2D !important;
    border-color: #153A2D !important;
}

/* Paksa komponen input tetap light */
.st-key-sec_input [data-baseweb="select"],
.st-key-sec_input [data-testid="stNumberInput"] {
    color-scheme: light !important;
}

/* DATE INPUT - FIX LIGHT BACKGROUND */

.st-key-sec_input [data-testid="stDateInput"] {
    color-scheme: light !important;
}

/* Pembungkus input tanggal */
.st-key-sec_input [data-testid="stDateInput"] [data-baseweb="input"] {
    background: #FFFFFF !important;
    border: 1px solid #8FA895 !important;
    box-shadow: none !important;
}

/* Lapisan dalam input */
.st-key-sec_input [data-testid="stDateInput"] [data-baseweb="input"] > div {
    background: #FFFFFF !important;
}

/* Angka tanggal */
.st-key-sec_input [data-testid="stDateInput"] input {
    background: #FFFFFF !important;
    color: #263B30 !important;
    -webkit-text-fill-color: #263B30 !important;
    color-scheme: light !important;
}

/* Tombol kalender */
.st-key-sec_input [data-testid="stDateInput"] button {
    background: #245B43 !important;
    border: 1px solid #245B43 !important;
    color: #FFFFFF !important;
}

/* Warna teks di dalam selectbox input */
.st-key-sec_input [data-baseweb="select"],
.st-key-sec_input [data-baseweb="select"] span {
    color: #1F3328 !important;
    -webkit-text-fill-color: #1F3328 !important;
}

/* Ikon kalender */
.st-key-sec_input [data-testid="stDateInput"] button svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    stroke: #FFFFFF !important;
}

/* CHECKBOX */
.st-key-sec_input input[type="checkbox"] {
    accent-color: #245B43 !important;
}

.st-key-sec_input [data-testid="stCheckbox"] [role="checkbox"],
.st-key-sec_input [data-baseweb="checkbox"] > div {
    background-color: #FFFFFF !important;
    border-color: #8FA895 !important;
}

/* Checkbox aktif */
.st-key-sec_input [role="checkbox"][aria-checked="true"],
.st-key-sec_input [data-baseweb="checkbox"] input:checked {
    background-color: #245B43 !important;
    border-color: #245B43 !important;
}

/* Fokus input */
.st-key-sec_input input:focus {
    border-color: #245B43 !important;
    box-shadow: 0 0 0 1px #245B43 !important;
}

/* Hover tombol */
.st-key-sec_input [data-testid="stNumberInput"] button:hover,
.st-key-sec_input [data-testid="stDateInput"] button:hover {
    background-color: #153A2D !important;
}

/* ===== FIX FINAL: TEKS PELUANG TRANSAKSI ===== */

.st-key-sec_deal,
.st-key-sec_deal * {
    opacity: 1 !important;
}

.st-key-sec_deal [data-testid="stMarkdownContainer"],
.st-key-sec_deal [data-testid="stMarkdownContainer"] *,
.st-key-sec_deal [data-testid="stCaptionContainer"],
.st-key-sec_deal [data-testid="stCaptionContainer"] *,
.st-key-sec_deal [data-testid="stWidgetLabel"],
.st-key-sec_deal [data-testid="stWidgetLabel"] *,
.st-key-sec_deal [data-testid="stMetricLabel"],
.st-key-sec_deal [data-testid="stMetricValue"],
.st-key-sec_deal [data-testid="stCheckbox"] label,
.st-key-sec_deal [data-testid="stCheckbox"] label *,
.st-key-sec_deal [data-testid="stSlider"] label,
.st-key-sec_deal [data-testid="stSlider"] label * {
    color: #245B43 !important;
    -webkit-text-fill-color: #245B43 !important;
    opacity: 1 !important;
}

/* Tombol di dalam Peluang Transaksi */
.st-key-sec_deal .stButton button {
    color: #245B43 !important;
    -webkit-text-fill-color: #245B43 !important;
    background: #FFFFFF !important;
    border: 1px solid #245B43 !important;
}

/* Kotak peluang deal */
.st-key-sec_deal [data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF !important;
}

/* =========================================
   FIX FINAL LABEL INPUT HASIL PANEN
   ========================================= */

/* Label semua widget input */
.st-key-sec_input [data-testid="stWidgetLabel"],
.st-key-sec_input [data-testid="stWidgetLabel"] *,
.st-key-sec_input [data-testid="stWidgetLabel"] label,
.st-key-sec_input [data-testid="stWidgetLabel"] p {
    color: #245B43 !important;
    -webkit-text-fill-color: #245B43 !important;
    opacity: 1 !important;
}

/* Label checkbox */
.st-key-sec_input [data-testid="stCheckbox"] label,
.st-key-sec_input [data-testid="stCheckbox"] label *,
.st-key-sec_input [data-testid="stCheckbox"] p {
    color: #245B43 !important;
    -webkit-text-fill-color: #245B43 !important;
    opacity: 1 !important;
}

/* Pastikan teks label tidak transparan */
.st-key-sec_input label {
    opacity: 1 !important;
}

/* Teks bantuan dan keterangan input */
.st-key-sec_input [data-testid="stCaptionContainer"],
.st-key-sec_input [data-testid="stCaptionContainer"] * {
    color: #52665B !important;
    -webkit-text-fill-color: #52665B !important;
    opacity: 1 !important;
}
/* Teks bantuan dan keterangan input */
.st-key-sec_input [data-testid="stCaptionContainer"],
.st-key-sec_input [data-testid="stCaptionContainer"] * {
    color: #52665B !important;
    -webkit-text-fill-color: #52665B !important;
    opacity: 1 !important;
}

/* ===== FIX DARK MODE: DROPDOWN, TANGGAL, CHECKBOX ===== */

.st-key-sec_input,
.st-key-sec_input * {
    color-scheme: light !important;
}

/* Kotak dropdown */
.st-key-sec_input [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #8FA895 !important;
}

/* Wrapper panah dropdown */
.st-key-sec_input [data-baseweb="select"] div:has(> svg) {
    background-color: #245B43 !important;
    border-radius: 0 6px 6px 0 !important;
}
.st-key-sec_input [data-baseweb="select"] div:has(> svg):hover {
    background-color: #153A2D !important;
}

/* Ikon panah putih */
.st-key-sec_input [data-baseweb="select"] svg,
.st-key-sec_input [data-baseweb="select"] svg * {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
}

/* Input tanggal: semua lapisan putih */
.st-key-sec_input [data-testid="stDateInput"] [data-baseweb="input"],
.st-key-sec_input [data-testid="stDateInput"] [data-baseweb="input"] > div,
.st-key-sec_input [data-testid="stDateInput"] [data-baseweb="base-input"],
.st-key-sec_input [data-testid="stDateInput"] input {
    background-color: #FFFFFF !important;
    color: #263B30 !important;
    -webkit-text-fill-color: #263B30 !important;
}

/* Tombol kalender: latar putih, ikon hijau */
.st-key-sec_input [data-testid="stDateInput"] button {
    background: #FFFFFF !important;
    border: none !important;
}
.st-key-sec_input [data-testid="stDateInput"] button:hover {
    background-color: #EAF2EB !important;
}
.st-key-sec_input [data-testid="stDateInput"] svg,
.st-key-sec_input [data-testid="stDateInput"] svg * {
    color: #245B43 !important;
    fill: #245B43 !important;
    stroke: #245B43 !important;
}

/* Checkbox: kotak putih, hijau saat dicentang */
.st-key-sec_input [data-baseweb="checkbox"] > span:first-child {
    background-color: #FFFFFF !important;
    border: 2px solid #8FA895 !important;
}
.st-key-sec_input [data-baseweb="checkbox"]:has(input:checked) > span:first-child {
    background-color: #245B43 !important;
    border-color: #245B43 !important;
}

/* Popup daftar pilihan dropdown */
div[data-baseweb="popover"],
div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] li {
    background-color: #FFFFFF !important;
    color: #263B30 !important;
}
div[data-baseweb="popover"] li:hover {
    background-color: #EAF2EB !important;
}
/* ===== FIX: LABEL CHECKBOX TIDAK TERPOTONG ===== */
.st-key-sec_input [data-testid="stCheckbox"] label,
.st-key-sec_input [data-testid="stCheckbox"] label > div,
.st-key-sec_input [data-testid="stCheckbox"] label p,
.st-key-sec_input [data-testid="stCheckbox"] label span,
.st-key-sec_input [data-testid="stCheckbox"] [data-testid="stMarkdownContainer"],
.st-key-sec_input [data-testid="stCheckbox"] [data-testid="stMarkdownContainer"] p {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    max-width: none !important;
    line-height: 1.4 !important;
}

.st-key-sec_input [data-testid="stCheckbox"] label {
    align-items: flex-start !important;
}
</style>
"""
# =========================================================
# HELPERS
# =========================================================

def html(value):
    st.html(textwrap.dedent(value).strip())


def fmt_int(n):
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "-"


def rupiah(value):
    try:
        number = float(value)
        if pd.isna(number):
            return "—"
        return "Rp " + f"{number:,.0f}".replace(",", ".")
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


def to01(series):
    return series.astype(str).str.strip().str.lower().isin(
        ["1", "1.0", "true", "yes", "ya"]
    ).astype(int)


def find_col(df, candidates):
    return next((c for c in candidates if c in df.columns), None)


def deal_rate(interactions):
    if len(interactions) and "matched" in interactions.columns:
        return to01(interactions["matched"]).mean() * 100
    return 0.0


def change_page(page):
    st.session_state["current_page"] = page
    st.session_state["_scroll_top"] = True
    st.session_state["_scroll_nonce"] = st.session_state.get("_scroll_nonce", 0) + 1
    st.rerun()


def scroll_to_top_if_needed():
    """Kembalikan posisi scroll ke atas hanya saat berpindah halaman."""
    if not st.session_state.pop("_scroll_top", False):
        return
    nonce = st.session_state.get("_scroll_nonce", 0)
    components.html(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const targets = [
                window.parent,
                doc.documentElement,
                doc.body,
                doc.querySelector('[data-testid="stAppViewContainer"]'),
                doc.querySelector('[data-testid="stMain"]'),
                doc.querySelector('section.main')
            ];
            const scrollNow = () => {{
                targets.forEach((el) => {{
                    if (!el) return;
                    if (typeof el.scrollTo === 'function') el.scrollTo(0, 0);
                    if ('scrollTop' in el) el.scrollTop = 0;
                }});
            }};
            scrollNow();
            setTimeout(scrollNow, 50);
            setTimeout(scrollNow, 150);
            setTimeout(scrollNow, 300);
            setTimeout(scrollNow, 500);
        }})();
        </script>
        <!-- scroll-{nonce} -->
        """,
        height=0,
    )


def section_head(eyebrow, title, copy):
    html(f"""
    <div class="section">
        <div class="eyebrow">{eyebrow}</div>
        <div class="section-title">{title}</div>
        <p class="section-copy">{copy}</p>
    </div>
    """)


def use_module(name, farmer_input):
    """Pakai modul anggota (src.<name>.render_tab) bila sudah ada.

    Jika modul belum ada -> False (halaman memakai preview).
    Jika modul ada tapi error -> tampilkan peringatan + detail error,
    lalu False supaya halaman tetap jalan dengan preview.
    """
    try:
        fn = importlib.import_module(f"src.ui.{name}").render_tab
    except ModuleNotFoundError as exc:
        if exc.name in {"src", "src.ui", f"src.ui.{name}"}:
            return False
        st.warning(f"Modul src.ui.{name} butuh library yang belum terpasang: {exc.name}. Menampilkan preview.")
        return False
    except AttributeError:
        return False
    except Exception as exc:
        st.warning(f"Modul src.ui.{name} gagal dimuat ({type(exc).__name__}). Menampilkan preview.")
        with st.expander("Detail error (untuk anggota pemilik modul)"):
            st.exception(exc)
        return False

    try:
        fn(farmer_input)
    except Exception as exc:
        # Biarkan kontrol alur Streamlit (rerun/stop) lewat seperti biasa.
        if type(exc).__name__ in {"RerunException", "StopException"}:
            raise
        st.warning(f"Modul src.{name} error saat dijalankan ({type(exc).__name__}). Menampilkan preview.")
        with st.expander("Detail error (untuk anggota pemilik modul)"):
            st.exception(exc)
        return False
    return True


@st.cache_data
def load_data():
    files = {
        "listings": "listings_clean.csv",
        "requests": "buyer_requests_clean.csv",
        "interactions": "interactions_clean.csv",
        "market": "market_prices_clean.csv",
        "suppliers": "suppliers_clean.csv",
    }
    missing = [f for f in files.values() if not (DATA_DIR / f).exists()]
    if missing:
        raise FileNotFoundError("File belum ada di data/processed: " + ", ".join(missing))
    return {k: pd.read_csv(DATA_DIR / f) for k, f in files.items()}


# =========================================================
# FARMER INPUT (disimpan di session_state)
# =========================================================

PACKAGING_OPTS = [
    "Keranjang Bambu Berventilasi", "Keranjang Plastik", "Kardus Berlubang",
    "Karung Jaring", "Karung Plastik 50 kg", "Karung Goni",
    "Karung Jumbo", "Peti Kayu", "Curah Pikap",
]


def farmer_options(data):
    listings = data["listings"]

    def options(col, fallback):
        if col in listings.columns:
            vals = sorted(listings[col].dropna().astype(str).unique().tolist())
            if vals:
                return vals
        return fallback

    return (
        options("product", ["Cabai Merah Besar", "Bawang Merah", "Jagung Pipilan",
                            "Gabah Kering Panen", "Tomat"]),
        options("area", ["Malang", "Kediri", "Blitar", "Probolinggo", "Nganjuk",
                         "Banyuwangi", "Jember"]),
        options("grade", ["A", "B", "C"]),
    )


def build_farmer(product, area, grade, packaging, qty, price, available, deliver):
    # Kunci Inggris dan Indonesia disediakan sekaligus untuk modul anggota.
    return {
        "product": product, "area": area, "grade": grade, "packaging": packaging,
        "quantity_kg": int(qty), "price_per_kg": int(price),
        "available_date": available, "can_deliver": bool(deliver),
        "produk": product, "wilayah": area, "jumlah_kg": int(qty),
        "harga_per_kg": int(price), "tanggal_tersedia": available,
    }


def default_farmer(data):
    products, areas, grades = farmer_options(data)
    product = products[0]
    price = 30000
    listings = data["listings"]

    if {"product", "price_per_kg"} <= set(listings.columns):
        median = pd.to_numeric(
            listings.loc[listings["product"].astype(str) == product, "price_per_kg"],
            errors="coerce",
        ).median()
        if pd.notna(median):
            price = int(min(100000, max(1000, round(median / 500) * 500)))

    grade = "B" if "B" in grades else grades[0]

    return build_farmer(product, areas[0], grade, PACKAGING_OPTS[0],
                        400, price, date.today(), False)


def get_farmer(data):
    return st.session_state.get("input_petani") or default_farmer(data)


def farmer_notice(farmer=None):
    """Tampilkan ringkasan input panen aktif sebagai referensi di setiap halaman."""
    if farmer is None:
        farmer = st.session_state.get("input_petani") or {}

    is_active = bool(st.session_state.get("farmer_saved", False))
    qty = int(farmer.get("quantity_kg", 0) or 0)
    price = int(farmer.get("price_per_kg", 0) or 0)
    deliver = "Sanggup Antar" if farmer.get("can_deliver") else "Ambil di Desa"
    product = escape(str(farmer.get("product", "-")))
    grade = escape(str(farmer.get("grade", "-")))
    area = escape(str(farmer.get("area", "-")))
    packaging = escape(str(farmer.get("packaging", "-")))

    if not is_active:
        html(f"""
        <div style="background:#F4F5F2;border:1px dashed #C8CEC8;border-radius:12px;
                    padding:11px 16px;margin:4px 0 18px;">
            <div style="display:flex;justify-content:space-between;align-items:center;
                        flex-wrap:wrap;gap:8px;">
                <span style="font-family:'Manrope',sans-serif;font-size:13px;
                             font-weight:700;color:#5A655E;">
                    Referensi Panen Belum Aktif
                </span>
                <span style="background:#E6E8E4;color:#5A655E;border:1px solid #D0D4CE;
                             padding:3px 10px;border-radius:999px;font-size:11px;font-weight:700;">
                    Nonaktif · Memakai Contoh Data
                </span>
            </div>
            <div style="font-size:12px;color:#6B756E;margin-top:6px;">
                Simpan form di halaman <strong>Input Hasil Panen</strong> untuk mengaktifkan estimasi harga, kecocokan segmen, dan peringkat peluang deal sesuai panen Anda.
            </div>
        </div>
        """)
        return

    badge = (
        '<span style="background:#D1E7DD;color:#0F5132;border:1px solid #BADBCC;'
        'padding:3px 10px;border-radius:999px;font-size:11px;font-weight:700;">'
        'Input Panen Aktif</span>'
    )

    chip_style = (
        "display:inline-flex;align-items:center;gap:4px;background:#FFFFFF;"
        "border:1px solid #D5E2D7;border-radius:999px;padding:4px 11px;"
        "font-size:12px;color:#1F3328;font-weight:500;"
    )
    lbl_style = "color:#5B7063;font-weight:600;"
    chips = [
        f'<span style="{chip_style}"><span style="{lbl_style}">Komoditas</span> {product}</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Stok</span> {qty:,} kg</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Grade</span> {grade}</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Harga</span> Rp {price:,}/kg</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Wilayah</span> {area}</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Kemasan</span> {packaging}</span>',
        f'<span style="{chip_style}"><span style="{lbl_style}">Antar</span> {deliver}</span>',
    ]

    html(f"""
    <div style="background:linear-gradient(135deg,#FFFFFF 0%,#EFF5F0 100%);
                border:1px solid #CFE0D3;border-radius:12px;
                padding:12px 16px;margin:4px 0 18px;
                box-shadow:0 3px 12px rgba(21,58,45,.05);">
        <div style="display:flex;justify-content:space-between;align-items:center;
                    flex-wrap:wrap;gap:8px;margin-bottom:9px;">
            <span style="font-family:'Manrope',sans-serif;font-size:13px;
                         font-weight:800;color:#245B43;">
                Referensi Panen Anda
            </span>
            {badge}
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:7px;">
            {''.join(chips)}
        </div>
    </div>
    """)


def require_saved_farmer(feature_name, key_suffix):
    """Minta petani menyimpan input panen sebelum menampilkan hasil ML personal."""
    if st.session_state.get("farmer_saved", False):
        return True
    with st.container(border=True):
        st.markdown(f"**{feature_name} Memerlukan Data Panen Anda**")
        st.caption(
            "Isi dan klik **Simpan Hasil Panen** di halaman **Input Hasil Panen** "
            "agar analisis dan rekomendasi dihitung sesuai panen Anda."
        )
        if st.button(
            "Isi Input Hasil Panen →",
            type="primary",
            key=f"go_input_{key_suffix}",
        ):
            change_page("Input Hasil Panen")
    return False


# =========================================================
# BRAND + NAV
# =========================================================

PAGES = [
    "Beranda",
    "Input Hasil Panen",
    "Harga Pasar",
    "Profil Pembeli",
    "Peluang Transaksi",
    "Asisten Tani",
]

NAV_ICONS = {
    "Asisten Tani": (":material/chat:", "Asisten Tani (Chatbot RAG)"),
}
NAV_COL_WEIGHTS = [0.95, 1.35, 1.08, 1.18, 1.38, 0.50, 0.50]


def render_header(data):
    with st.container(key="header_bar"):
        brand_col, nav_col = st.columns([2.1, 6.4], gap="medium")
        with brand_col:
            html("""
            <div class="brand">
                <div class="brand-icon">🌱</div>
                <div>
                    <div class="brand-title">TaniLink</div>
                    <div class="brand-sub">Agriculture • Market • Technology</div>
                </div>
            </div>
            """)
        with nav_col:
            cols = st.columns(NAV_COL_WEIGHTS, gap="small")
            for i, page in enumerate(PAGES):
                icon_name, tooltip = NAV_ICONS.get(page, (None, None))
                label = "" if icon_name else page
                with cols[i]:
                    if st.button(
                        label,
                        key=f"nav_button_{i}",
                        icon=icon_name,
                        help=tooltip,
                        type=(
                            "primary"
                            if st.session_state["current_page"] == page
                            else "secondary"
                        ),
                        use_container_width=True,
                    ):
                        change_page(page)
            with cols[len(PAGES)]:
                if st.button(
                    "",
                    key="nav_button_methodology",
                    icon=":material/info:",
                    help="Metodologi & Arsitektur Teknis",
                    type="secondary",
                    use_container_width=True,
                ):
                    show_methodology_dialog(data)


# =========================================================
# HOME
# =========================================================

def render_hero():
    html("""
    <div class="hero">
        <div class="hero-inner">
            <div class="hero-kicker">
                PERTANIAN • PASAR • TEKNOLOGI
            </div>

            <h1>
                Hasil Panen Lebih Bernilai.<br>
                Peluang Pasar Lebih Luas.
            </h1>

            <div class="hero-copy">
                TaniLink membantu petani membandingkan harga pasar,
                menawarkan hasil panen, dan menemukan peluang pembeli
                dalam satu platform.
            </div>

            <div class="hero-tag">
                DEMO PLATFORM · MENGGUNAKAN DATA SINTETIS
            </div>
        </div>
    </div>
    """)


def render_categories(data):
    listings = data["listings"]

    products = (
        listings["product"].fillna("").astype(str).str.lower()
        if "product" in listings.columns
        else pd.Series([], dtype=str)
    )

    html("""
    <div id="beranda-kategori" class="section-anchor"></div>
    <div class="section-divider"></div>
    <div class="section">
        <div class="eyebrow">Jelajahi Komoditas</div>
        <div class="category-grid-title">
            Apa Hasil Panen Anda?
        </div>
        <p class="section-copy">
            Pilih komoditas untuk melihat penawaran dan informasi harga
            sebagai bahan pertimbangan sebelum menjual hasil panen.
        </p>
    </div>
    """)

    # Hitung jumlah penawaran setiap kategori
    category_counts = {}

    for category in CATEGORY_KEYWORDS:
        keywords = CATEGORY_KEYWORDS[category]

        count = int(
            products.apply(
                lambda p: any(k in p for k in keywords)
            ).sum()
        )

        category_counts[category] = count

    # Hanya tampilkan kategori yang memiliki penawaran
    available_categories = [
        category
        for category, count in category_counts.items()
        if count > 0
    ]

    if not available_categories:
        st.info("Belum ada penawaran komoditas tersedia.")
        return

    selected_cat = st.session_state.get("selected_home_category")

    for row_start in range(0, len(available_categories), 3):
        batch = available_categories[row_start:row_start + 3]
        columns = st.columns(len(batch), gap="small")

        for col, category in zip(columns, batch):
            count = category_counts[category]
            is_selected = selected_cat == category

            with col:
                html(f"""
                <div class="category-card"
                     style="background-image:
                        linear-gradient(
                            0deg,
                            rgba(12,35,24,.85),
                            rgba(12,35,24,.05)
                        ),
                        url('{CATEGORY_IMAGES[category]}'),
                        url('{IMAGE_FARM}');">

                    <div>
                        <div class="category-card-title">
                            {escape(category)}
                        </div>
                        <div class="category-card-count">
                            {count} Penawaran
                        </div>
                    </div>
                </div>
                """)

                if st.button(
                    "Tutup Ringkasan" if is_selected else "Lihat Ringkasan →",
                    key=f"category_{category}",
                    type="primary" if is_selected else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["selected_home_category"] = None if is_selected else category
                    st.rerun()

    if selected_cat and selected_cat in CATEGORY_KEYWORDS:
        kws = CATEGORY_KEYWORDS[selected_cat]
        cat_df = listings[products.apply(lambda p: any(k in p for k in kws))].copy()
        if not cat_df.empty and "product" in cat_df.columns:
            averages = market_average(data)
            price_col = find_col(cat_df, ["asking_price_per_kg", "price_per_kg", "price"])
            qty_col = find_col(cat_df, ["quantity_kg", "stock_kg", "needed_kg"])

            rows = []
            for prod, grp in cat_df.groupby("product", sort=True):
                avg_mkt = averages.get(str(prod))
                if avg_mkt is None and price_col:
                    avg_mkt = pd.to_numeric(grp[price_col], errors="coerce").mean()
                avg_qty = pd.to_numeric(grp[qty_col], errors="coerce").mean() if qty_col else None
                rows.append({
                    "Komoditas": str(prod),
                    "Jumlah Penawaran": int(len(grp)),
                    "Rata-rata Stok (kg)": f"{int(round(avg_qty)):,} kg" if pd.notna(avg_qty) else "-",
                    "Rata-rata Harga (Rp/kg)": rupiah(avg_mkt) if pd.notna(avg_mkt) else "-",
                })

            with st.container(border=True):
                h_l, h_r = st.columns([4, 1.5])
                with h_l:
                    st.markdown(f"#### Ringkasan Komoditas: {selected_cat}")
                    st.caption("Data sintetis untuk demonstrasi. Bukan data transaksi nyata.")
                with h_r:
                    if st.button(
                        "Input Hasil Panen →",
                        type="primary",
                        key="cat_go_input",
                        use_container_width=True,
                    ):
                        first_prod = rows[0]["Komoditas"] if rows else None
                        if first_prod:
                            st.session_state["input_petani"] = {
                                **get_farmer(data),
                                "product": first_prod,
                            }
                        change_page("Input Hasil Panen")

                st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def market_average(data):
    market = data.get("market", pd.DataFrame())

    prod_col = find_col(market, ["product", "commodity", "komoditas", "nama_komoditas"])
    price_col = find_col(market, ["ref_price_per_kg", "price_per_kg", "market_price",
                                  "price", "harga", "harga_per_kg", "avg_price"])

    if market.empty or not prod_col or not price_col:
        return {}

    prices = pd.to_numeric(market[price_col], errors="coerce")

    return prices.groupby(market[prod_col].astype(str)).mean().to_dict()


def render_featured_products(data):
    listings = data["listings"]
    averages = market_average(data)

    html("""
    <div id="beranda-penawaran" class="section-anchor"></div>
    <div class="section-divider"></div>
    <div class="section">
        <div class="eyebrow">Referensi Penawaran</div>
        <div class="category-grid-title">Contoh Penawaran Hasil Panen</div>
        <p class="section-copy">
             Lihat harga penawaran dari petani lain sebagai referensi
             sebelum menentukan harga jual hasil panen Anda.
             Data yang ditampilkan merupakan data simulasi.
        </p>
    </div>
    """)

    if listings.empty:
        st.info("Belum ada data pembanding yang tersedia.")
        return

    products = listings.head(3)

    for row_start in range(0, len(products), 3):
        columns = st.columns(3, gap="medium")
        batch = products.iloc[row_start:row_start + 3]

        for col, (_, item) in zip(columns, batch.iterrows()):
            with col:
                product = safe_text(item.get("product"), "Komoditas")
                image_url = product_image(product)

                # Bandingkan harga listing dengan rata-rata pasar
                avg = averages.get(product)
                price_value = pd.to_numeric(item.get("price_per_kg"), errors="coerce")

                if avg and pd.notna(price_value):
                    diff = (price_value / avg - 1) * 100
                    compare = f"{diff:+.0f}% dari rata-rata pasar"
                else:
                    compare = "Acuan harga pasar"

                html(f"""
                <div class="featured-card">
                    <div class="featured-image"
                         style="background-image: url('{image_url}'), url('{IMAGE_FARM}');"></div>
                    <div class="featured-content">
                        <div class="featured-name">{escape(product)}</div>
                        <div class="featured-location">
                            📍 {escape(safe_text(item.get("area")))}
                            · Varietas {escape(safe_text(item.get("variety")))}
                        </div>
                        <div class="featured-price">{rupiah(item.get("price_per_kg"))}</div>
                        <div class="featured-info">
                            📊 {escape(compare)}<br>
                            ⭐ Grade: {escape(safe_text(item.get("grade")))}
                        </div>
                    </div>
                </div>
                """)

    if st.button("Bandingkan dengan harga saya →", type="primary",
                 key="featured_market"):
        change_page("Harga Pasar")


def render_stats(data):
    rate = deal_rate(data["interactions"])

    html(f"""
    <div class="stats-band">
        <div class="stat">
            <div class="stat-number">{len(data['suppliers']):,}+</div>
            <div class="stat-label">Petani & Supplier</div>
        </div>

        <div class="stat">
            <div class="stat-number">{len(data['listings']):,}+</div>
            <div class="stat-label">Penawaran Hasil Panen</div>
        </div>

        <div class="stat">
            <div class="stat-number">{len(data['requests']):,}+</div>
            <div class="stat-label">Permintaan Pembeli</div>
        </div>

        <div class="stat">
            <div class="stat-number">{rate:.0f}%</div>
            <div class="stat-label">Tingkat Keberhasilan Transaksi</div>
        </div>
    </div>

    <div class="overview-jumps">
        <a class="overview-jump-btn" href="#beranda-kategori">Jelajahi Komoditas ↓</a>
        <a class="overview-jump-btn" href="#beranda-penawaran">Contoh Penawaran ↓</a>
        <a class="overview-jump-btn" href="#beranda-pembeli">Profil Pembeli ↓</a>
        <a class="overview-jump-btn" href="#beranda-peluang">Peluang Transaksi ↓</a>
        <a class="overview-jump-btn" href="#beranda-asisten">Asisten Tani ↓</a>
    </div>
    """)


def render_home_segments_preview(data):
    """Section ringkasan tipe pembeli yang menjembatani ke halaman Profil Pembeli."""
    requests_df = data.get("requests", pd.DataFrame())
    buyers_df = data.get("buyers", pd.DataFrame())

    html("""
    <div id="beranda-pembeli" class="section-anchor"></div>
    <div class="section-divider"></div>
    <div class="section">
        <div class="eyebrow">Profil Pembeli</div>
        <div class="category-grid-title">Kenali Karakter Pembeli di Jawa Timur</div>
        <p class="section-copy">
            Pahami tipe pembeli aktif berdasarkan volume kebutuhan, standar grade,
            dan batas harga beli sebelum menawarkan hasil panen Anda.
        </p>
    </div>
    """)

    if requests_df.empty or "buyer_type" not in requests_df.columns:
        st.info(f"Tersedia {len(buyers_df):,} buyer terdaftar untuk dianalisis.")
    else:
        grouped = (
            requests_df.groupby("buyer_type", as_index=False)
            .agg(
                req_count=("request_id", "count"),
                avg_kg=("needed_kg", "mean"),
                avg_price=("max_price_per_kg", "mean"),
            )
            .sort_values("req_count", ascending=False)
        )
        cols = st.columns(min(4, len(grouped)), gap="medium")
        for col, (_, row) in zip(cols, grouped.head(4).iterrows()):
            with col:
                html(f"""
                <div class="home-preview-card">
                    <div>
                        <div class="hpc-top">
                            <div class="hpc-title">{escape(safe_text(row['buyer_type']))}</div>
                            <span class="hpc-pill">{int(row['req_count']):,} req</span>
                        </div>
                        <div class="hpc-sub">Rata-rata batas harga</div>
                        <div class="hpc-metric">{rupiah(row['avg_price'])}/kg</div>
                    </div>
                    <div class="hpc-foot">
                        Rata-rata kebutuhan: <b>{int(round(row['avg_kg'])):,} kg</b>
                    </div>
                </div>
                """)

    if st.button("Lihat Profil Pembeli →", type="primary", key="home_to_segments"):
        change_page("Profil Pembeli")


def render_home_deals_preview(data):
    """Section cuplikan permintaan buyer aktif yang menjembatani ke Peluang Transaksi."""
    requests_df = data.get("requests", pd.DataFrame())

    html("""
    <div id="beranda-peluang" class="section-anchor"></div>
    <div class="section-divider"></div>
    <div class="section">
        <div class="eyebrow">Peluang Transaksi</div>
        <div class="category-grid-title">Permintaan Buyer yang Sedang Aktif</div>
        <p class="section-copy">
            Cuplikan permintaan pembeli dari dataset demonstrasi. Ukur peluang deal
            dan simulasi What-If untuk hasil panen Anda.
        </p>
    </div>
    """)

    if requests_df.empty:
        st.info("Belum ada permintaan buyer aktif.")
    else:
        if "needed_date" in requests_df.columns:
            sample = (
                requests_df.assign(
                    _sort_dt=pd.to_datetime(requests_df["needed_date"], errors="coerce")
                )
                .sort_values("_sort_dt", ascending=False, na_position="last")
                .head(3)
            )
        else:
            sample = requests_df.head(3)
        cols = st.columns(len(sample), gap="medium")
        for col, (_, req) in zip(cols, sample.iterrows()):
            with col:
                html(f"""
                <div class="home-preview-card gold">
                    <div>
                        <div class="hpc-top">
                            <div class="hpc-title">{escape(safe_text(req.get('buyer_name'), 'Buyer'))}</div>
                            <span class="hpc-pill">{escape(safe_text(req.get('needed_date'), '-'))}</span>
                        </div>
                        <div class="hpc-sub">
                            {escape(safe_text(req.get('buyer_type')))} · {escape(safe_text(req.get('product')))} · {escape(safe_text(req.get('target_area')))}
                        </div>
                        <div class="hpc-metric">Maks {rupiah(req.get('max_price_per_kg'))}/kg</div>
                    </div>
                    <div class="hpc-foot">
                        Butuh <b>{int(req.get('needed_kg', 0)):,} kg</b> · Min. Grade <b>{escape(safe_text(req.get('min_grade')))}</b>
                    </div>
                </div>
                """)

    if st.button("Cek Peluang Transaksi →", type="primary", key="home_to_deals"):
        change_page("Peluang Transaksi")


def render_home_assistant_preview(data):
    """Section pengenalan Asisten Tani AI (RAG + sitasi sumber)."""
    n_hist = len(data.get("interactions", pd.DataFrame()))
    n_reqs = len(data.get("requests", pd.DataFrame()))

    html("""
    <div id="beranda-asisten" class="section-anchor"></div>
    <div class="section-divider"></div>
    <div class="section">
        <div class="eyebrow">Asisten Tani AI</div>
        <div class="category-grid-title">Panduan Mutu, Kemasan &amp; Syarat Buyer</div>
        <p class="section-copy">
            Konsultasikan kendala sortir, kemasan pascapanen, atau syarat pengiriman buyer.
            Setiap jawaban menyertakan sitasi sumber dokumen lokal.
        </p>
    </div>
    """)

    topics = [
        ("Panduan Kemasan", "📦 Standar Kemasan", "Kemasan apa yang paling aman untuk komoditas mudah rusak agar tidak ditolak buyer?"),
        ("Standar Mutu", "⭐ Syarat Grade Mutu", "Apa perbedaan syarat Grade A dan B untuk UMKM Olahan dibanding Pasar Induk?"),
        ("Logistik & Kirim", "🚚 Strategi Pengiriman", f"Dari {n_reqs:,} permintaan & {n_hist:,} transaksi, kapan sebaiknya antar sendiri?"),
    ]
    cols = st.columns(3, gap="medium")
    for idx, (col, (tag, title, desc)) in enumerate(zip(cols, topics)):
        with col:
            with st.container(border=True, key=f"ask_card_{idx}"):
                html(f"""
                <div style="min-height:112px;display:flex;flex-direction:column;justify-content:space-between;">
                    <div>
                        <div class="hpc-top">
                            <div class="hpc-title">{escape(title)}</div>
                            <span class="hpc-pill">{escape(tag)}</span>
                        </div>
                        <div class="hpc-sub" style="color:#263B30;line-height:1.55;margin-bottom:0;">{escape(desc)}</div>
                    </div>
                    <div class="hpc-foot" style="margin-top:12px;margin-bottom:4px;">
                        Dijawab dengan sitasi dokumen &amp; panduan lokal
                    </div>
                </div>
                """)
                if st.button(
                    "Tanyakan Ini →",
                    key=f"home_ask_topic_{idx}",
                    use_container_width=True,
                ):
                    st.session_state["pending_assistant_question"] = desc
                    change_page("Asisten Tani")

    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            [0, 1, 2].forEach((i) => {
                const card = doc.querySelector('.st-key-ask_card_' + i);
                if (!card || card.dataset.boundClick) return;
                card.dataset.boundClick = '1';
                card.addEventListener('click', (e) => {
                    if (e.target.closest('button')) return;
                    const btn = card.querySelector('button');
                    if (btn) btn.click();
                });
            });
        })();
        </script>
        """,
        height=0,
    )


# =========================================================
# INPUT HASIL PANEN
# =========================================================

def render_input(data):
    section_head(
        "UNTUK PETANI",
        "Ceritakan hasil panen Anda.",
        "Lengkapi informasi hasil panen untuk membandingkan harga pasar, "
        "mengenali calon pembeli, dan melihat peluang transaksi."
    )

    saved = get_farmer(data)
    products, areas, grades = farmer_options(data)

    def idx(options, value):
        return options.index(value) if value in options else 0

    with st.container(border=True, key="sec_input"):
        with st.form("farmer_harvest_form"):

            # BARIS 1: INFORMASI KOMODITAS
            c1, c2, c3, c4 = st.columns(4)

            product = c1.selectbox(
                "Komoditas",
                products,
                index=idx(products, saved["product"])
            )

            area = c2.selectbox(
                "Wilayah",
                areas,
                index=idx(areas, saved["area"])
            )

            grade = c3.selectbox(
                "Kualitas hasil panen",
                grades,
                index=idx(grades, saved["grade"])
            )

            packaging = c4.selectbox(
                "Jenis kemasan",
                PACKAGING_OPTS,
                index=idx(PACKAGING_OPTS, saved["packaging"])
            )

            # BARIS 2: INFORMASI PENJUALAN
            c5, c6, c7, c8 = st.columns(4)

            qty = c5.number_input(
                "Jumlah tersedia (kg)",
                min_value=50,
                max_value=10000,
                value=min(10000, max(50, saved["quantity_kg"])),
                step=50
            )

            price = c6.number_input(
                "Harga jual yang diinginkan (Rp/kg)",
                min_value=1000,
                max_value=100000,
                value=min(100000, max(1000, saved["price_per_kg"])),
                step=500
            )

            available = c7.date_input(
                "Tanggal hasil panen tersedia",
                value=saved["available_date"]
            )

            c8.write("")
            deliver = c8.checkbox(
                "Bersedia mengantar ke pembeli",
                value=saved["can_deliver"]
            )

            submitted = st.form_submit_button(
                "Simpan Hasil Panen",
                type="primary",
                use_container_width=True
            )

    # SIMPAN INPUT PETANI
    if submitted:
        st.session_state["input_petani"] = build_farmer(
            product,
            area,
            grade,
            packaging,
            qty,
            price,
            available,
            deliver
        )
        st.session_state["mk_product"] = product
        st.session_state["farmer_saved"] = True
        st.session_state["accepted_requests"] = []

        st.success(
            "Informasi hasil panen berhasil disimpan!"
        )

    # NAVIGASI SETELAH INPUT TERSIMPAN
    if "input_petani" in st.session_state:
        st.markdown("### Langkah Selanjutnya")
        st.caption(
            "Gunakan informasi hasil panen Anda untuk melihat "
            "analisis dan peluang pasar."
        )

        n1, n2, n3 = st.columns(3)

        if n1.button(
            "Bandingkan Harga →",
            type="primary",
            key="go_market",
            use_container_width=True
        ):
            change_page("Harga Pasar")

        if n2.button(
            "Lihat Profil Pembeli →",
            type="primary",
            key="go_segment",
            use_container_width=True
        ):
            change_page("Profil Pembeli")

        if n3.button(
            "Lihat Peluang Transaksi →",
            type="primary",
            key="go_deal",
            use_container_width=True
        ):
            change_page("Peluang Transaksi")


# =========================================================
# HARGA PASAR
# =========================================================

def render_market(data, farmer):
    section_head(
        "Harga &amp; pasar",
        "Bandingkan harga Anda<br>dengan pasar.",
        "Ringkasan data prototipe dan pergerakan harga komoditas.",
    )
    farmer_notice(farmer)

    st.markdown("""
    <style>
    /* Angka statistik */
    .st-key-sec_market [data-testid="stMetricValue"] {
        color: #245B43 !important;
        font-weight: 700 !important;
    }

    /* Label statistik */
    .st-key-sec_market [data-testid="stMetricLabel"] {
        color: #52665B !important;
    }

    /* Pemberitahuan contoh data */
    div[data-testid="stAlert"] {
        background-color: #EAF2EB !important;
        border: 1px solid #C9DCCB !important;
        color: #245B43 !important;
    }

    div[data-testid="stAlert"] p {
        color: #245B43 !important;
    }

    /* Dropdown komoditas */
    .st-key-sec_market [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background-color: #245B43 !important;
        border: 1px solid #245B43 !important;
    }

    /* Tulisan pilihan yang sedang dipilih */
    .st-key-sec_market [data-testid="stSelectbox"] [data-baseweb="select"] span {
        color: #FFFFFF !important;
    }

    /* Ikon panah dropdown */
    .st-key-sec_market [data-testid="stSelectbox"] [data-baseweb="select"] svg {
        fill: #FFFFFF !important;
    }

    /* Pilihan saat dropdown dibuka */
    div[data-baseweb="popover"] li {
        color: #245B43 !important;
        background-color: #FFFFFF !important;
    }
    </style>
    """, unsafe_allow_html=True)

    market = data["market"].copy()

    with st.container(border=True, key="sec_market"):
        # Modul Harga Wajar (Anggota 2) tampil utama di atas.
        if require_saved_farmer("Estimasi Harga Wajar Panen Anda", "market"):
            use_module("tab_harga", farmer)

        st.divider()
        st.markdown("#### Pergerakan harga pasar")

        prod_col = find_col(
            market,
            ["product", "commodity", "komoditas", "nama_komoditas"]
        )
        price_col = find_col(
            market,
            ["ref_price_per_kg", "price_per_kg", "market_price",
             "price", "harga", "harga_per_kg", "avg_price"]
        )
        date_col = find_col(
            market,
            ["price_date", "date", "tanggal", "record_date"]
        )

        if market.empty or price_col is None:
            st.info("Data harga pasar belum tersedia.")
        else:
            market[price_col] = pd.to_numeric(market[price_col], errors="coerce")
            market = market.dropna(subset=[price_col])

            if prod_col:
                options = sorted(market[prod_col].dropna().astype(str).unique().tolist())
                if options:
                    if st.session_state.get("mk_product") not in options:
                        st.session_state["mk_product"] = (
                            farmer["product"] if farmer["product"] in options else options[0]
                        )
                    chosen = st.selectbox(
                        "Komoditas pembanding", options,
                        key="mk_product"
                    )
                    market = market[market[prod_col].astype(str) == chosen]

            if market.empty:
                st.info("Tidak ada data untuk komoditas ini.")
            else:
                avg = market[price_col].mean()

                p1, p2, p3 = st.columns(
                    [1, 1, 1],
                    gap="medium"
                )

                with p1:
                    with st.container(key="market_avg_card"):
                        st.metric(
                            "Rata-rata harga pasar",
                            rupiah(avg)
                        )

                with p2:
                    with st.container(key="market_farmer_card"):
                        if st.session_state.get("farmer_saved", False):
                            st.metric(
                                "Harga Anda",
                                rupiah(farmer["price_per_kg"]),
                                delta=(
                                    f"{(farmer['price_per_kg'] / avg - 1) * 100:+.0f}% vs pasar"
                                    if avg else None
                                ),
                                delta_color="off",
                            )
                        else:
                            st.metric(
                                "Harga Anda",
                                "Belum diisi",
                                delta="Simpan Input Panen",
                                delta_color="off",
                            )

                with p3:
                    with st.container(key="price_range_card"):
                        st.metric(
                            "Rentang harga",
                            f"{rupiah(market[price_col].min())} - {rupiah(market[price_col].max())}"
                        )

                if date_col:
                    market[date_col] = pd.to_datetime(
                        market[date_col],
                        errors="coerce"
                    )

                    trend = (
                        market.dropna(subset=[date_col])
                        .groupby(date_col, as_index=False)[price_col]
                        .mean()
                        .sort_values(date_col)
                    )

                    if not trend.empty:
                        st.altair_chart(
                            alt.Chart(trend).mark_line(
                                color="#245B43",
                                point=alt.OverlayMarkDef(
                                    color="#D8B56D",
                                    size=65
                                ),
                                strokeWidth=3
                            ).encode(
                                x=alt.X(f"{date_col}:T", title=None),
                                y=alt.Y(
                                    f"{price_col}:Q",
                                    title="Rp/kg",
                                    axis=alt.Axis(format=",.0f")
                                ),
                                tooltip=[
                                    alt.Tooltip(f"{date_col}:T"),
                                    alt.Tooltip(
                                        f"{price_col}:Q",
                                        format=",.0f"
                                    )
                                ],
                            ).properties(
                                height=300,
                                background="#FFFFFF"
                            ).configure_view(
                                fill="#FFFFFF",
                                strokeOpacity=0
                            ).configure_axis(
                                labelColor="#52665B",
                                titleColor="#245B43",
                                gridColor="#E8EEE9",
                                domainColor="#DCE5DD"
                            ),
                            use_container_width=True,
                        )


# =========================================================
# SEGMEN BUYER
# =========================================================

@st.cache_data(show_spinner=False)
def load_buyer_segments_for_app():
    """Ambil hasil clustering dari modul ML milik anggota tim."""
    from src.ml.ml_segments import get_buyer_segments
    return get_buyer_segments()


GRADE_RANK = {"A": 3, "B": 2, "C": 1}

SEGMENTS = [
    dict(name="UMKM Fokus Mutu & Kemasan", share=24, rate=52, n=480, qty=550, min_grade="B",
         max_price=31000, needs_delivery=True, buyer_type="UMKM Olahan",
         profile=[0.40, 0.78, 0.65, 0.80, 0.85]),
    dict(name="Pasar Induk Volume Besar", share=34, rate=48, n=680, qty=1250, min_grade="C",
         max_price=28000, needs_delivery=False, buyer_type="Pasar Induk",
         profile=[0.82, 0.45, 0.92, 0.35, 0.76]),
    dict(name="Grosir Jemput Desa", share=28, rate=44, n=540, qty=1650, min_grade="B",
         max_price=29000, needs_delivery=False, buyer_type="Grosir",
         profile=[0.95, 0.58, 0.72, 0.60, 0.68]),
    dict(name="Restoran Premium Tepat Waktu", share=14, rate=39, n=299, qty=260, min_grade="A",
         max_price=33500, needs_delivery=True, buyer_type="Restoran/Katering",
         profile=[0.22, 0.95, 0.35, 0.98, 0.55]),
]
ASPECTS = ["Volume", "Harga maks", "Cepat bayar", "Ketat mutu", "Match rate"]


def summary_table_html(summary, labels):
    """Tabel ringkasan cluster sebagai HTML kustom (warna terkontrol penuh)."""
    text_cols = {"cluster_label", "recommended_strategy"}
    int_cols = {"cluster", "buyer_count"}
    cols = list(summary.columns)

    head_cells = []
    for c in cols:
        label = escape(labels.get(c, c.replace("_", " ").title()))
        cls = "left" if c in text_cols else ""
        head_cells.append(f'<th class="{cls}">{label}</th>')

    body_rows = []
    for _, row in summary.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            if c in text_cols:
                cls = "name" if c == "cluster_label" else "strategy"
                cells.append(f'<td class="{cls}">{escape(safe_text(v))}</td>')
            elif c in int_cols:
                try:
                    txt = str(int(v))
                except (TypeError, ValueError):
                    txt = "—"
                cells.append(f'<td class="num"><span class="pill">{txt}</span></td>')
            else:
                try:
                    txt = f"{float(v):,.2f}"
                except (TypeError, ValueError):
                    txt = "—"
                cells.append(f'<td class="num">{txt}</td>')
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    return (
        '<div class="tl-table-wrap"><table class="tl-table">'
        "<thead><tr>" + "".join(head_cells) + "</tr></thead>"
        "<tbody>" + "".join(body_rows) + "</tbody>"
        "</table></div>"
    )


def buyer_table_html(df, columns, labels, max_rows=500):
    """Tabel detail buyer sebagai HTML kustom (scroll + header menempel)."""
    text_cols = {"buyer_id", "buyer_type", "cluster_label", "recommended_strategy"}
    int_cols = {"cluster", "request_count"}

    head_cells = []
    for c in columns:
        cls = "left" if c in text_cols else ""
        head_cells.append(f'<th class="{cls}">{escape(labels.get(c, c))}</th>')

    body_rows = []
    for _, row in df.head(max_rows).iterrows():
        cells = []
        for c in columns:
            v = row[c]
            if c in text_cols:
                cls = {"buyer_id": "left name", "recommended_strategy": "left strategy"}.get(c, "left")
                cells.append(f'<td class="{cls}">{escape(safe_text(v))}</td>')
            elif c in int_cols:
                try:
                    txt = str(int(v))
                except (TypeError, ValueError):
                    txt = "—"
                if c == "cluster":
                    txt = f'<span class="pill">{txt}</span>'
                cells.append(f'<td class="num">{txt}</td>')
            else:
                try:
                    txt = f"{float(v):,.2f}"
                except (TypeError, ValueError):
                    txt = "—"
                cells.append(f'<td class="num">{txt}</td>')
        body_rows.append("<tr>" + "".join(cells) + "</tr>")

    return (
        '<div class="tl-table-wrap tl-scroll"><table class="tl-table">'
        "<thead><tr>" + "".join(head_cells) + "</tr></thead>"
        "<tbody>" + "".join(body_rows) + "</tbody>"
        "</table></div>"
    )


def render_farmer_segment_fit(buyers, data, farmer):
    """Bandingkan hasil panen petani dengan segmen K-Means dan tampilkan contoh permintaan."""
    requests_df = data.get("requests", pd.DataFrame())
    f_qty = int(farmer.get("quantity_kg", 400))
    f_grade_str = str(farmer.get("grade", "B"))
    f_grade = GRADE_RANK.get(f_grade_str, 2)
    f_price = int(farmer.get("price_per_kg", 30000))
    f_deliver = bool(farmer.get("can_deliver", False))
    f_product = str(farmer.get("product", ""))
    f_area = str(farmer.get("area", ""))

    st.markdown("### Kecocokan Panen Anda dengan Segmen Buyer")
    if not require_saved_farmer("Kecocokan Panen dengan Segmen Buyer", "segment"):
        st.divider()
        return

    st.caption(
        f"**Panen Anda:** {f_qty:,} kg {f_product}, Grade {f_grade_str}, "
        f"{f_area} — diurutkan berdasarkan kesesuaian terhadap hasil clustering."
    )

    grade_num_to_str = {3: "A", 2: "B", 1: "C"}
    total_buyers = max(1, len(buyers))
    seg_profiles = []

    for label, grp in buyers.groupby("cluster_label", dropna=True):
        buyer_ids = set(grp["buyer_id"].dropna().astype(str)) if "buyer_id" in grp.columns else set()
        seg_reqs = (
            requests_df[requests_df["buyer_id"].astype(str).isin(buyer_ids)]
            if not requests_df.empty and "buyer_id" in requests_df.columns
            else pd.DataFrame()
        )
        prod_reqs = (
            seg_reqs[seg_reqs["product"] == f_product]
            if not seg_reqs.empty and "product" in seg_reqs.columns
            else pd.DataFrame()
        )
        price_src = prod_reqs if not prod_reqs.empty else seg_reqs

        typ_qty = int(round(pd.to_numeric(grp.get("avg_needed_kg"), errors="coerce").median() or 500))
        avg_g_num = pd.to_numeric(grp.get("avg_min_grade"), errors="coerce").median()
        g_key = int(min(3, max(1, round(avg_g_num)))) if pd.notna(avg_g_num) else 2
        min_grade = grade_num_to_str[g_key]
        med_price = (
            int(round(pd.to_numeric(price_src["max_price_per_kg"], errors="coerce").median()))
            if not price_src.empty and "max_price_per_kg" in price_src.columns and pd.notna(price_src["max_price_per_kg"].median())
            else f_price
        )
        deliv_rate = float(pd.to_numeric(grp.get("delivery_rate"), errors="coerce").mean() or 0.0)
        needs_delivery = deliv_rate >= 0.5
        deal_pct = float(pd.to_numeric(grp.get("deal_rate"), errors="coerce").mean() or 0.0) * 100
        share_pct = round(len(grp) * 100 / total_buyers)

        fit = 0
        if f_grade >= GRADE_RANK[min_grade]:
            fit += 2
        if f_qty >= typ_qty * 0.6:
            fit += 1
        if (not needs_delivery) or f_deliver:
            fit += 1

        seg_profiles.append({
            "label": str(label),
            "count": len(grp),
            "share_pct": share_pct,
            "deal_pct": deal_pct,
            "typ_qty": typ_qty,
            "min_grade": min_grade,
            "med_price": med_price,
            "needs_delivery": needs_delivery,
            "fit": fit,
            "reqs": seg_reqs,
            "prod_reqs": prod_reqs,
        })

    if not seg_profiles:
        return

    seg_profiles.sort(
        key=lambda s: (s["deal_pct"] > 0, not s["reqs"].empty, s["fit"], s["deal_pct"]),
        reverse=True,
    )

    # Tampilkan kartu segmen ringkas (maks 3 per baris agar rapi untuk 4-6 cluster)
    for start in range(0, len(seg_profiles), 3):
        row_items = seg_profiles[start:start + 3]
        cols = st.columns(len(row_items), gap="small")
        for idx_in_row, seg in enumerate(row_items):
            global_idx = start + idx_in_row
            if seg["deal_pct"] <= 0:
                tag = "Penyesuaian"
            elif global_idx == 0:
                tag = "Paling Cocok"
            elif seg["fit"] >= 3:
                tag = "Alternatif"
            else:
                tag = "Penyesuaian"
            with cols[idx_in_row]:
                with st.container(border=True):
                    st.markdown(f"**{seg['label']}**")
                    st.caption(f"{tag} • {seg['share_pct']}% buyer ({seg['count']} buyer)")
                    st.caption(f"Hist. deal: **{seg['deal_pct']:.1f}%** • Min. Grade {seg['min_grade']}")

    selected_name = st.selectbox(
        "Pilih Segmen untuk Bandingkan dengan Panen Anda:",
        [s["label"] for s in seg_profiles],
        key="segment_compare_select",
    )
    sel = next(s for s in seg_profiles if s["label"] == selected_name)

    comp_rows = [
        {
            "Aspek": "Volume (kg)",
            "Panen Anda": f"{f_qty:,} kg",
            "Tipikal Segmen": f"~{sel['typ_qty']:,} kg",
            "Status": "Cocok" if f_qty >= sel["typ_qty"] * 0.6 else "Stok Kurang",
        },
        {
            "Aspek": "Mutu (Grade)",
            "Panen Anda": f"Grade {f_grade_str}",
            "Tipikal Segmen": f"Min. Grade {sel['min_grade']}",
            "Status": "Cocok" if f_grade >= GRADE_RANK[sel["min_grade"]] else "Grade Kurang",
        },
        {
            "Aspek": "Harga (Rp/kg)",
            "Panen Anda": f"Rp {f_price:,}",
            "Tipikal Segmen": f"Maks ~Rp {sel['med_price']:,}",
            "Status": "Cocok" if f_price <= sel["med_price"] else "Di Atas Batas",
        },
        {
            "Aspek": "Pengantaran",
            "Panen Anda": "Bisa Antar" if f_deliver else "Ambil di Desa",
            "Tipikal Segmen": "Wajib Antar" if sel["needs_delivery"] else "Bisa Jemput",
            "Status": "Cocok" if (not sel["needs_delivery"] or f_deliver) else "Butuh Armada",
        },
    ]

    sample_reqs = sel["prod_reqs"].head(4) if not sel["prod_reqs"].empty else sel["reqs"].head(4)
    req_cols = [
        c for c in ["request_id", "buyer_type", "target_area", "needed_kg", "min_grade", "max_price_per_kg"]
        if c in sample_reqs.columns
    ]

    col_tbl_l, col_tbl_r = st.columns(2, gap="medium")
    with col_tbl_l:
        st.caption("Perbandingan Panen Anda vs Segmen Ini")
        st.dataframe(pd.DataFrame(comp_rows), hide_index=True, use_container_width=True, height=178)
    with col_tbl_r:
        st.caption("Contoh Permintaan Buyer di Segmen Ini (kolom aktual data)")
        if not sample_reqs.empty and req_cols:
            st.dataframe(sample_reqs[req_cols], hide_index=True, use_container_width=True, height=178)
        else:
            st.info("Belum ada contoh permintaan untuk segmen ini.")

    st.divider()


def render_segments(data, farmer):
    section_head(
        "Segmen buyer",
        "Siapa yang paling cocok<br>membeli panen Anda?",
        "Analisis karakteristik buyer berdasarkan pola permintaan, volume, transaksi, dan repeat order.",
    )
    farmer_notice(farmer)

    try:
        with st.spinner("Memuat hasil segmentasi buyer..."):
            result = load_buyer_segments_for_app()
    except Exception as exc:
        st.error("Modul segmentasi buyer belum berhasil dimuat.")
        st.caption("Periksa file src/ml/ml_segments.py dan fungsi get_buyer_segments().")
        st.exception(exc)
        return

    required_keys = {
        "buyer_segments_df", "cluster_summary_df",
        "silhouette_score", "pca_explained_variance",
    }
    missing_keys = required_keys.difference(result.keys())
    if missing_keys:
        st.error("Output modul segmentasi belum sesuai format integrasi.")
        st.write("Bagian yang belum tersedia:", ", ".join(sorted(missing_keys)))
        return

    buyers = result["buyer_segments_df"].copy()
    summary = result["cluster_summary_df"].copy()
    silhouette = result["silhouette_score"]
    variance = result["pca_explained_variance"]

    if buyers.empty:
        st.warning("Belum ada data buyer yang dapat disegmentasikan.")
        return

    required_columns = {"cluster", "PC1", "PC2", "cluster_label"}
    missing_columns = required_columns.difference(buyers.columns)
    if missing_columns:
        st.error("Kolom hasil segmentasi belum lengkap: " + ", ".join(sorted(missing_columns)))
        return

    # Gaya khusus halaman segmentasi agar tabel dan grafik konsisten dengan tema TaniLink.
    st.markdown("""
    <style>
    .buyer-intro {
        background: #EAF2EB; border-left: 4px solid #245B43;
        border-radius: 8px; padding: 12px 16px; margin: 8px 0 20px;
        color: #345443; font-size: 13px;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid #D8E2D5 !important;
        border-radius: 10px !important;
        overflow: hidden !important;
        background: #F5F1E7 !important;
        --gdg-bg-cell: #F5F1E7;
        --gdg-bg-cell-medium: #EEE8D9;
        --gdg-bg-cell-light: #FAF7EF;
        --gdg-bg-header: #245B43;
        --gdg-bg-header-hover: #1D4D38;
        --gdg-bg-header-has-focus: #1D4D38;
        --gdg-text-dark: #263B30;
        --gdg-text-medium: #46564B;
        --gdg-text-light: #647568;
        --gdg-text-header: #FFFFFF;
        --gdg-border-color: #D8E2D5;
        --gdg-horizontal-border-color: #D8E2D5;
        --gdg-accent-color: #D8B56D;
        color-scheme: light !important;
    }
    [data-testid="stDataFrame"] [role="grid"] { font-size: 12px; }
    [data-testid="stSelectbox"] label { color: #245B43; font-weight: 700; }
    [data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #DFE9E0;
        border-radius: 12px; padding: 14px 16px;
        box-shadow: 0 4px 14px rgba(21,58,45,.045);
    }
    [data-testid="stMetricLabel"] { color: #66766B !important; }
    [data-testid="stMetricValue"] { color: #245B43 !important; font-weight: 800 !important; }

    /* Tabel ringkasan cluster (HTML kustom) */
    .tl-table-wrap {
        border: 1px solid #D8E2D5; border-radius: 12px; overflow-x: auto;
        background: #FFFFFF; box-shadow: 0 4px 14px rgba(21,58,45,.05);
        margin: 6px 0 20px;
    }
    .tl-table {
        width: 100%; min-width: 920px; border-collapse: separate;
        border-spacing: 0; font-size: 13px;
    }
    .tl-table thead th {
        background: #245B43; color: #FFFFFF; font-weight: 700; font-size: 11px;
        letter-spacing: .06em; text-transform: uppercase; padding: 14px 16px;
        text-align: center; white-space: nowrap; border-bottom: 3px solid #D8B56D;
    }
    .tl-table thead th.left { text-align: left; }
    .tl-table td {
        padding: 14px 16px; color: #263B30; background: #FFFFFF;
        border-bottom: 1px solid #E8EEE8; vertical-align: middle; line-height: 1.6;
    }
    .tl-table tbody tr:nth-child(even) td { background: #F7F8F3; }
    .tl-table tbody tr:hover td { background: #EAF2EB; }
    .tl-table tbody tr:last-child td { border-bottom: 0; }
    .tl-table td.num { text-align: center; font-variant-numeric: tabular-nums; }
    .tl-table td.name { font-weight: 700; color: #153A2D; white-space: nowrap; }
    .tl-table td.strategy { min-width: 340px; color: #46564B; }
    .tl-table .pill {
        display: inline-block; min-width: 30px; padding: 3px 10px;
        border-radius: 20px; background: #EAF2EB; color: #245B43; font-weight: 700;
    }

    .tl-table-wrap.tl-scroll { max-height: 430px; overflow-y: auto; }
    .tl-table-wrap.tl-scroll .tl-table { min-width: 0; }
    .tl-table-wrap.tl-scroll thead th { position: sticky; top: 0; z-index: 2; }
    .tl-table td.left { text-align: left; }

    /* Teks caption, paragraf, dan label di halaman Profil Pembeli */
    .st-key-sec_segment [data-testid="stCaptionContainer"],
    .st-key-sec_segment [data-testid="stCaptionContainer"] *,
    .st-key-sec_segment [data-testid="stMarkdownContainer"] p,
    .st-key-sec_segment [data-testid="stWidgetLabel"],
    .st-key-sec_segment [data-testid="stWidgetLabel"] * {
        color: #52665B !important;
        -webkit-text-fill-color: #52665B !important;
        opacity: 1 !important;
    }
    .st-key-sec_segment [data-testid="stWidgetLabel"],
    .st-key-sec_segment [data-testid="stWidgetLabel"] * {
        color: #245B43 !important;
        -webkit-text-fill-color: #245B43 !important;
    }
    .st-key-sec_segment button[kind="primary"] p,
    .st-key-sec_segment button[data-testid="stBaseButton-primary"] p {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }
    </style>
    """, unsafe_allow_html=True)

    with st.container(border=True, key="sec_segment"):
        st.markdown(
            '<div class="buyer-intro">Hasil segmentasi menggunakan K-Means. '
            'Pilih cluster untuk melihat profil dan karakteristik buyer secara lebih terarah.</div>',
            unsafe_allow_html=True,
        )

        # METRIK UTAMA
        m1, m2, m3 = st.columns(3, gap="medium")
        m1.metric("Total Buyer", fmt_int(len(buyers)))
        m2.metric("Jumlah Cluster", fmt_int(buyers["cluster"].nunique()))
        try:
            score = float(silhouette)
            m3.metric("Silhouette Score", f"{score:.4f}")
        except (TypeError, ValueError):
            m3.metric("Silhouette Score", "—")

        render_farmer_segment_fit(buyers, data, farmer)

        # RINGKASAN CLUSTER
        st.markdown("### Ringkasan Segmentasi Buyer")
        st.caption("Gambaran jumlah buyer, aktivitas permintaan, transaksi, dan strategi untuk setiap cluster.")

        summary_labels = {
            "cluster": "Cluster",
            "cluster_label": "Nama Segmen",
            "recommended_strategy": "Rekomendasi Strategi",
            "buyer_count": "Jumlah Buyer",
            "avg_request": "Rata-rata Permintaan",
            "avg_quantity": "Rata-rata Kebutuhan (kg)",
            "avg_deal_rate": "Rata-rata Deal",
            "avg_repeat_order": "Rata-rata Repeat Order",
        }

        # Tabel ringkasan cluster - tema TaniLink
        html(summary_table_html(summary, summary_labels))

        st.markdown("### Visualisasi Segmentasi Buyer")
        try:
            explained = float(sum(variance)) * 100
            st.caption(f"Dua komponen PCA menjelaskan {explained:.2f}% variasi data.")
        except (TypeError, ValueError):
            st.caption("Informasi explained variance PCA tidak tersedia.")

        tooltip_cols = [col for col in [
            "buyer_id", "cluster_label", "request_count",
            "avg_needed_kg", "deal_rate", "repeat_order_avg",
        ] if col in buyers.columns]
        cluster_order = sorted(buyers["cluster_label"].dropna().astype(str).unique().tolist())
        pca_chart = (
            alt.Chart(buyers)
            .mark_circle(size=85, opacity=0.82, stroke="#FFFFFF", strokeWidth=0.7)
            .encode(
                x=alt.X("PC1:Q", title="Komponen Utama 1", axis=alt.Axis(grid=True, tickCount=6)),
                y=alt.Y("PC2:Q", title="Komponen Utama 2", axis=alt.Axis(grid=True, tickCount=6)),
                color=alt.Color(
                    "cluster_label:N", title="Segmen Buyer",
                    sort=cluster_order,
                    scale=alt.Scale(range=CHART_RANGE),
                    legend=alt.Legend(orient="bottom", direction="horizontal", columns=3),
                ),
                tooltip=tooltip_cols,
            )
            .properties(height=390, background="#FFFFFF", padding={"left": 10, "right": 10, "top": 12, "bottom": 8})
            .configure_view(fill="#FFFFFF", stroke="#E5ECE6", strokeWidth=1)
            .configure_axis(
                labelColor="#607066", titleColor="#245B43",
                gridColor="#EAF0EB", domainColor="#D8E2DA",
                tickColor="#D8E2DA", labelFont="DM Sans", titleFont="DM Sans",
            )
            .configure_legend(
                labelColor="#46564B", titleColor="#245B43",
                labelFont="DM Sans", titleFont="DM Sans",
                symbolSize=100, padding=12,
            )
        )
        st.altair_chart(pca_chart, use_container_width=True)

        # DETAIL BUYER + FILTER
        st.markdown("### Detail Profil Buyer")
        labels = sorted(buyers["cluster_label"].dropna().astype(str).unique().tolist())
        selected_cluster = st.selectbox(
            "Filter berdasarkan segmen buyer",
            ["Semua Cluster"] + labels,
            key="buyer_cluster_filter",
        )
        filtered = buyers.copy()
        if selected_cluster != "Semua Cluster":
            filtered = filtered[filtered["cluster_label"].astype(str) == selected_cluster]

        st.caption(f"Menampilkan {len(filtered):,} dari {len(buyers):,} buyer.")
        detail_labels = {
            "buyer_id": "ID Buyer",
            "buyer_type": "Tipe Buyer",
            "cluster": "Cluster",
            "cluster_label": "Nama Segmen",
            "request_count": "Jumlah Permintaan",
            "avg_needed_kg": "Kebutuhan Rata-rata (kg)",
            "deal_rate": "Tingkat Deal",
            "repeat_order_avg": "Repeat Order",
            "recommended_strategy": "Rekomendasi Strategi",
        }
        display_columns = [col for col in detail_labels if col in filtered.columns]
        html(buyer_table_html(filtered, display_columns, detail_labels))


# =========================================================
# PELUANG DEAL (WHAT-IF)
# =========================================================

def render_deals(farmer):
    section_head(
        "Peluang deal",
        "Coba skenario sebelum<br>mengajukan penawaran.",
        "Geser harga, tempo bayar, armada, dan kemasan untuk melihat perubahan peluang deal.",
    )
    farmer_notice(farmer)

    if not require_saved_farmer("Peringkat Buyer & Simulasi Peluang Deal", "deal"):
        return

    if use_module("tab_deal", farmer):
        return

    if "accepted_requests" not in st.session_state:
        st.session_state.accepted_requests = []

    base_price = farmer["price_per_kg"]
    base_vent = "Keranjang" in str(farmer["packaging"])

    with st.container(border=True, key="sec_deal"):
        st.caption("Preview: skor peluang masih dummy sampai modul ML tersambung.")

        w1, w2 = st.columns(2, gap="large")
        with w1:
            sim_price = st.slider(
                "Harga jual (Rp/kg)", max(1000, int(base_price * 0.7)),
                int(base_price * 1.3), base_price, 500, key=f"sim_price_{base_price}",
            )
            sim_days = st.slider("Tempo pembayaran (0 = tunai, hari)", 0, 14, 0, key="sim_days")
        with w2:
            st.write("")
            sim_deliver = st.checkbox("Sediakan armada antar", value=farmer["can_deliver"],
                                      key=f"sim_deliver_{farmer['can_deliver']}")
            sim_vent = st.checkbox("Pakai kemasan berventilasi", value=base_vent,
                                   key=f"sim_vent_{base_vent}")

        bonus = (
            (6 if sim_price < base_price else -5 if sim_price > base_price else 0)
            + (7 if sim_deliver and not farmer["can_deliver"] else 0)
            + (5 if sim_vent and not base_vent else 0)
            + (4 if sim_days >= 3 else 0)
        )

        requests = [
            dict(id="REQ-041", name=f"UMKM Olahan {farmer['area']} #2", type="UMKM Olahan",
                 area=farmer["area"], kg=max(150, int(farmer["quantity_kg"] * 0.75)),
                 grade=farmer["grade"], price=int(base_price * 1.05),
                 delivery="Wajib antar", base=82,
                 pos=["Kemasan cocok", "Stok mencukupi"],
                 neg=[] if sim_deliver else ["Perlu antar ke gudang buyer"]),
            dict(id="REQ-108", name="Lapak Segar Malang #1", type="Pasar Induk", area="Malang",
                 kg=farmer["quantity_kg"], grade="B", price=base_price,
                 delivery="Bisa jemput", base=75,
                 pos=["Bisa jemput di desa", "Grade memenuhi standar"],
                 neg=["Jarak antar kabupaten ~95 km"]),
            dict(id="REQ-219", name="Grosir Pangan Kediri #3", type="Grosir", area="Kediri",
                 kg=farmer["quantity_kg"] + 150, grade="B", price=int(base_price * 0.96),
                 delivery="Bisa jemput", base=64,
                 pos=["Bayar tunai saat serah terima"],
                 neg=["Butuh 150 kg lebih banyak dari stok Anda"]),
        ]

        for r in requests:
            prob = max(15, min(98, r["base"] + bonus))
            delta = prob - r["base"]
            with st.container(border=True):
                a, b, c = st.columns([4, 2, 2])
                with a:
                    st.markdown(f"**{r['name']}** (`{r['id']}` - {r['type']})")
                    st.write(f"Area **{r['area']}** | Butuh **{r['kg']:,} kg** | "
                             f"Min. grade **{r['grade']}** | "
                             f"Maks **{rupiah(r['price'])}/kg** | {r['delivery']}")
                    st.caption("  ".join([f"(+) {p}" for p in r["pos"]]
                                         + [f"(-) {n}" for n in r["neg"]]))
                with b:
                    st.metric("Peluang deal", f"{prob}%",
                              delta=f"{delta:+d}% skenario" if delta else None)
                with c:
                    st.write("")
                    if r["id"] in st.session_state.accepted_requests:
                        st.success("Penawaran terkirim")
                    elif st.button("Ajukan penawaran", key=f"accept_{r['id']}"):
                        st.session_state.accepted_requests.append(r["id"])
                        st.rerun()


# =========================================================
# ASISTEN (CHATBOT)
# =========================================================

def render_assistant(farmer):
    section_head(
        "Asisten petani",
        "Tanya syarat buyer,<br>grade, dan kemasan.",
        "Jawaban disertai sumber supaya bisa Anda periksa.",
    )
    farmer_notice(farmer)

    if use_module("tab_chatbot", farmer):
        return

    p, a, q = farmer["product"], farmer["area"], farmer["quantity_kg"]

    if "dummy_chat" not in st.session_state:
        st.session_state.dummy_chat = [
            {"role": "user",
             "text": f"Apa yang harus saya siapkan untuk menjual {p} ke UMKM di {a}?"},
            {"role": "assistant",
             "text": (f"Stok Anda ({q:,} kg) cukup untuk kebutuhan UMKM Olahan di {a}. "
                      f"Sortir sesuai Grade {farmer['grade']} sebelum muat dan pastikan kemasan "
                      f"**{farmer['packaging']}** menjaga kesegaran selama pengiriman."),
             "citations": [
                 f"[REQ-041 | buyer_request] UMKM Olahan {a} mencari {p} minimal Grade {farmer['grade']}.",
                 f"[GUIDE-002 | commodity_guide] Standar mutu dan penanganan pascapanen {p}."]},
        ]

    with st.container(border=True, key="sec_chat"):
        st.caption("Preview: balasan masih dummy sampai modul RAG tersambung.")

        for msg in st.session_state.dummy_chat:
            with st.chat_message(msg["role"]):
                st.markdown(msg["text"])
                if msg.get("citations"):
                    with st.expander("Sumber yang digunakan"):
                        for cit in msg["citations"]:
                            st.caption(f"- {cit}")

        with st.form("chat_form", clear_on_submit=True):
            question = st.text_input("Pertanyaan Anda")
            if st.form_submit_button("Kirim") and question.strip():
                st.session_state.dummy_chat.append({"role": "user", "text": question})
                st.session_state.dummy_chat.append({
                    "role": "assistant",
                    "text": (f"(Preview) Pertanyaan tentang *{question}* untuk {p} di {a} "
                             "akan dijawab oleh modul RAG."),
                    "citations": [f"[GUIDE-001 | commodity_guide] Acuan mutu dan pengemasan {p}."],
                })
                st.rerun()


# =========================================================
# METODOLOGI & ARSITEKTUR TEKNIS (POPUP DIALOG)
# =========================================================

@st.dialog("Metodologi & Arsitektur Teknis", width="large")
def show_methodology_dialog(data):
    st.caption(
        "Dokumentasi teknis dataset sintetis, preprocessing, tiga model Machine Learning, dan arsitektur RAG."
    )
    st.info("Data sintetis untuk demonstrasi. Bukan data transaksi nyata.")

    with st.container(key="sec_methodology"):
        st.markdown("### 1. Alur Pipeline Sistem")
        pipe_cols = st.columns(5, gap="small")
        pipe_steps = [
            ("1. Data Sintetis", "src/data/generate_data.py menghasilkan 8 tabel mentah (SEED=42) beserta variasi kotor & outlier."),
            ("2. Preprocessing", "preprocess.ipynb membersihkan duplikat, typo fuzzy, satuan, IQR outlier, & imputasi."),
            ("3. Tiga Model ML", "Regresi Kuantil (harga), K-Means + PCA (segmen buyer), & Random Forest (peluang deal)."),
            ("4. Indeks RAG", "ChromaDB mengindeks 5.391 dokumen lokal memakai LocalHashingEmbedding (512 fitur)."),
            ("5. Antarmuka Web", "Streamlit menyajikan rekomendasi terukur beserta sitasi sumber & label data sintetis."),
        ]
        for col, (title, desc) in zip(pipe_cols, pipe_steps):
            with col:
                html(f"""
                <div class="home-preview-card" style="min-height:132px;margin-bottom:8px;">
                    <div>
                        <div class="hpc-title" style="font-size:14px;margin-bottom:6px;">{escape(title)}</div>
                        <div class="hpc-sub" style="color:#263B30;line-height:1.5;margin-bottom:0;">{escape(desc)}</div>
                    </div>
                </div>
                """)

        st.divider()
        st.markdown("### 2. Dataset Sintetis & Data Preprocessing (`preprocess.ipynb`)")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Komoditas / Kategori", "12 / 6")
        m2.metric("Wilayah Jawa Timur", "11")
        m3.metric("Penawaran Bersih", fmt_int(len(data["listings"])))
        m4.metric("Dataset ML Interaksi", f"{fmt_int(len(data['interactions']))} × 40")

        st.write(
            "Tahap pembersihan menangani duplikasi ID, konversi satuan (`ton`, `kuintal`, `kg`), "
            "parsing harga Rupiah, 3 format tanggal, pencocokan fuzzy `difflib.get_close_matches` (`cutoff=0.72`), "
            "perbaikan outlier `10x` & IQR per komoditas, serta imputasi modus/median per komoditas "
            "(menurunkan skewness `quantity_kg` dari `1.508` ke `0.071` dan `price_per_kg` dari `1.342` ke `0.242` pada `log1p`)."
        )

        n_buyers = (
            len(pd.read_csv(DATA_DIR / "buyers_clean.csv"))
            if (DATA_DIR / "buyers_clean.csv").exists()
            else 151
        )
        n_guides = (
            len(pd.read_csv(DATA_DIR / "commodity_guides_clean.csv"))
            if (DATA_DIR / "commodity_guides_clean.csv").exists()
            else 187
        )
        n_routes = (
            len(pd.read_csv(DATA_DIR / "logistics_routes_clean.csv"))
            if (DATA_DIR / "logistics_routes_clean.csv").exists()
            else 127
        )
        db_rows = [
            {"Tabel": "commodity_guides", "Baris Bersih": f"{n_guides:,}", "Keterangan": "Panduan mutu grade A/B/C, logistik wilayah, dan pascapanen"},
            {"Tabel": "buyers", "Baris Bersih": f"{n_buyers:,} (157 mentah)", "Keterangan": "Profil buyer B2B, tempo bayar, & ketelitian mutu"},
            {"Tabel": "suppliers", "Baris Bersih": f"{len(data['suppliers']):,} (169 mentah)", "Keterangan": "Kelompok tani pemasok, akses desa, & kesiapan antar"},
            {"Tabel": "logistics_routes", "Baris Bersih": f"{n_routes:,}", "Keterangan": "Estimasi jarak (km) & biaya angkut per kg antarkabupaten"},
            {"Tabel": "market_prices", "Baris Bersih": f"{len(data['market']):,}", "Keterangan": "Acuan harga mingguan per komoditas dan wilayah"},
            {"Tabel": "buyer_requests", "Baris Bersih": f"{len(data['requests']):,} (762 mentah)", "Keterangan": "Permintaan aktif, kebutuhan kg, min. grade, & maks harga"},
            {"Tabel": "listings", "Baris Bersih": f"{len(data['listings']):,} (1.766 mentah)", "Keterangan": "Penawaran panen petani beserta varietas, kemasan, & kadar air"},
            {"Tabel": "interactions", "Baris Bersih": f"{len(data['interactions']):,}", "Keterangan": "Riwayat pencocokan transaksi & catatan feedback"},
        ]
        st.dataframe(pd.DataFrame(db_rows), hide_index=True, use_container_width=True)

        st.divider()
        st.markdown("### 3. Evaluasi Tiga Model Machine Learning")
        ml1, ml2, ml3 = st.columns(3, gap="medium")
        with ml1:
            with st.container(border=True):
                st.markdown("**ML 1 — Estimasi Harga Wajar**")
                st.caption("GradientBoostingRegressor Kuantil (q10, q50, q90) pada target log(price_per_kg)")
                st.write("- **R² (Test Set):** `0.9652`")
                st.write("- **MAE / RMSE:** `Rp 1,840` / `Rp 2,493` per kg")
                st.write("- **MAPE:** `10.97%` (`1,699` sampel latih)")
        with ml2:
            with st.container(border=True):
                st.markdown("**ML 2 — Segmentasi Buyer**")
                st.caption("StandardScaler + K-Means (k=6) + Reduksi PCA 2D")
                st.write("- **Buyer Terklaster:** `151` buyer (`6` segmen)")
                st.write("- **Silhouette Score:** `0.2539`")
                st.write("- **PCA Explained Variance:** `40.44%` (pelabelan dinamis dari centroid)")
        with ml3:
            with st.container(border=True):
                st.markdown("**ML 3 — Prediksi Peluang Deal**")
                st.caption("Random Forest vs Logistic Regression + Simulasi What-If")
                st.write("- **CV ROC-AUC:** `0.9603` (RF) vs `0.8608` (LR)")
                st.write("- **Test ROC-AUC:** `0.9589`")
                st.write("- **Accuracy / F1:** `0.8958` / `0.8698`")

        st.divider()
        st.markdown("### 4. Arsitektur RAG, Anti-Halusinasi, & Batasan MVP")
        r1, r2 = st.columns(2, gap="medium")
        with r1:
            st.write(
                "**RAG & Generative AI (`src/rag/rag_retriever.py`, `src/rag/explainer.py`):**\n"
                "- **Vector Store:** `ChromaDB` lokal dengan `5,391` dokumen terindeks (`buyer_requests`, `interactions`, `commodity_guides`, `suppliers`).\n"
                "- **Embedding Lokal:** `LocalHashingEmbedding` (`HashingVectorizer` 512 dimensi) agar berjalan cepat tanpa unduhan model eksternal.\n"
                "- **Anti-Halusinasi & Fallback:** Jawaban LLM (`Google Gemini API`) dibatasi pada hasil ML + sitasi dokumen RAG (`REQ-xxx`, `GUIDE-xxx`, `INT-xxx`), dengan **Template-Based Fallback** deterministik saat offline atau tanpa API key."
            )
        with r2:
            st.write(
                "**Privasi & Ruang Lingkup MVP:**\n"
                "- **Tujuan Platform:** Mendukung transparansi harga dan akses pasar untuk **mengurangi ketergantungan terhadap tengkulak**.\n"
                "- **Privasi:** Nol data pribadi nyata (tanpa nomor telepon, NIK, atau alamat asli)."
            )


# =========================================================
# FOOTER + MAIN
# =========================================================

def render_footer():
    html("""
    <div class="footer">
        <div>
            <b style="color:#FFFFFF">TaniLink</b>
            · Connecting Agriculture to Opportunity
        </div>
        <div>© 2026 TaniLink · Prototype demonstration · Synthetic data</div>
    </div>
    """)


@st.dialog("Mohon Maaf, Terjadi Gangguan")
def show_global_error_dialog():
    st.write(
        "Mohon maaf atas ketidaknyamanannya. Sistem mengalami kendala sementara saat memuat halaman ini."
    )
    st.info(
        "**Laporkan Kendala (Contact Person):**\n"
        "- Email Tim TaniLink: `wokojidodo@gmail.com`\n"
        "- GitHub Issues: https://github.com/FinnJyd/TaniLink/issues"
    )
    if st.button("Kembali ke Beranda", type="primary", use_container_width=True, key="global_err_dialog_home"):
        change_page("Beranda")
        st.rerun()


def main():
    html(CSS)

    try:
        data = load_data()
    except Exception as exc:
        st.error("Data TaniLink belum dapat dimuat.")
        st.exception(exc)
        st.stop()

    st.session_state["platform_data"] = data

    if st.session_state.get("current_page") not in PAGES:
        st.session_state["current_page"] = "Beranda"

    render_header(data)

    current = st.session_state["current_page"]
    farmer = get_farmer(data)

    try:
        if current == "Beranda":
            render_hero()
            render_stats(data)
            render_categories(data)
            render_featured_products(data)
            render_home_segments_preview(data)
            render_home_deals_preview(data)
            render_home_assistant_preview(data)

        elif current == "Input Hasil Panen":
            render_input(data)

        elif current == "Harga Pasar":
            render_market(data, farmer)

        elif current == "Profil Pembeli":
            render_segments(data, farmer)

        elif current == "Peluang Transaksi":
            render_deals(farmer)

        elif current == "Asisten Tani":
            render_assistant(farmer)
    except Exception:
        import traceback
        traceback.print_exc()
        st.warning("Halaman sedang mengalami gangguan sementara. Silakan kembali ke Beranda atau laporkan kendala.")
        show_global_error_dialog()

    render_footer()
    scroll_to_top_if_needed()


if __name__ == "__main__":
    main()