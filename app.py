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
}

CATEGORY_IMAGES = {
    "Sayuran": IMAGE_VEGETABLE,
    "Buah-buahan": IMAGE_FRUIT,
    "Beras & Padi": IMAGE_GABAH,
    "Palawija": IMAGE_CORN,
    "Perkebunan": IMAGE_PLANTATION,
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

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; color: var(--text); }
.stApp { background: var(--cream); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], footer { visibility: hidden; }
.block-container { max-width: 1280px; padding: 0 2rem 3rem 2rem; }

h1, h2, h3, h4 {
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -.03em;
    color: var(--dark) !important;
    font-weight: 800 !important;
}
p { line-height: 1.7; }

/* ---------- Brand ---------- */
.brandbar {
    display: flex; align-items: center; justify-content: space-between;
    background: var(--dark);
    border-bottom: 3px solid var(--gold);
    border-radius: 8px 8px 0 0;
    padding: 10px 22px; min-height: 66px;
}
.brand { display: flex; align-items: center; gap: 11px; padding: 5px 0; }
.brand-icon {
    width: 42px; height: 42px; border-radius: 50%; background: white; color: var(--green);
    display: flex; align-items: center; justify-content: center; font-size: 22px;
}
.brand-title { font-family: 'Manrope'; font-weight: 800; color: white; font-size: 21px; line-height: 1; }
.brand-sub {
    font-size: 9px; color: #C4D6CA; letter-spacing: .15em;
    text-transform: uppercase; margin-top: 5px;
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
.st-key-nav { margin: 10px 0 4px; }
.st-key-nav [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: .4rem; }

/* ---------- Hero ---------- */
.hero {
    min-height: 455px; border-radius: 0 0 8px 8px; overflow: hidden; position: relative;
    display: flex; align-items: center;
    background-image:
        linear-gradient(90deg, rgba(9,31,23,.84) 0%, rgba(9,31,23,.57) 48%, rgba(9,31,23,.12) 100%),
        url('https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1800&q=85');
    background-size: cover; background-position: center 52%;
}
.hero-inner { padding: 60px 7%; max-width: 790px; color: white; }
.hero-kicker {
    display: inline-block; padding: 8px 13px; border: 1px solid rgba(255,255,255,.35);
    border-radius: 30px; background: rgba(255,255,255,.10); font-size: 10px;
    letter-spacing: .18em; font-weight: 800; text-transform: uppercase; color: #D7E8D9;
}
.hero h1 {
    font-size: clamp(34px, 5.2vw, 64px) !important; line-height: 1.08;
    color: white !important; margin-top: 20px; margin-bottom: 20px;
}
.hero-copy { font-size: 14px; line-height: 1.9; color: #E5EEE7; max-width: 570px; }
.hero-tag {
    display: inline-block; margin-top: 22px; padding: 9px 13px;
    border: 1px solid rgba(255,255,255,.35); background: rgba(255,255,255,.10);
    color: white; font-size: 10px; letter-spacing: .08em; text-transform: uppercase;
}

/* ---------- Section ---------- */
.section { padding: 40px 0 16px 0; }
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
    color: white; padding: 30px 25px; margin-top: 28px; border-radius: 8px 8px 0 0;
}
.stat { padding: 8px 25px; border-right: 1px solid rgba(255,255,255,.17); }
.stat:last-child { border: 0; }
.stat-number { font-family: 'Manrope'; font-size: 34px; font-weight: 800; color: white; }
.stat-label { font-size: 11px; color: #C4D6CA; margin-top: 4px; }
.stats-note {
    padding: 10px 16px; background: #F5F8F5; border: 1px solid #E8EEE8; border-top: 0;
    color: #718078; font-size: 10px; text-align: right; border-radius: 0 0 8px 8px;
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

/* ---------- Footer ---------- */
.footer {
    margin-top: 55px; padding: 27px 0; border-top: 1px solid var(--line);
    display: flex; justify-content: space-between; gap: 15px; flex-wrap: wrap;
    color: #87938B; font-size: 11px;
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
    st.rerun()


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
        fn = importlib.import_module(f"src.{name}").render_tab
    except ModuleNotFoundError as exc:
        if exc.name in {"src", f"src.{name}"}:
            return False
        st.warning(f"Modul src.{name} butuh library yang belum terpasang: {exc.name}. Menampilkan preview.")
        return False
    except AttributeError:
        return False
    except Exception as exc:
        st.warning(f"Modul src.{name} gagal dimuat ({type(exc).__name__}). Menampilkan preview.")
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


def farmer_notice():
    if "input_petani" not in st.session_state:
        st.caption("Memakai contoh data. Isi halaman **Input Hasil Panen** agar hasil sesuai panen Anda.")


# =========================================================
# BRAND + NAV
# =========================================================

def render_brand():
    html("""
    <div class="brandbar">
        <div class="brand">
            <div class="brand-icon">🌱</div>
            <div>
                <div class="brand-title">TaniLink</div>
                <div class="brand-sub">Agriculture • Market • Technology</div>
            </div>
        </div>
    </div>
    """)


PAGES = [
    "Beranda",
    "Input Hasil Panen",
    "Harga Pasar",
    "Profil Pembeli",
    "Peluang Transaksi",
    "Asisten Tani",
]


def render_nav():
    with st.container(key="nav"):
        cols = st.columns(len(PAGES), gap="small")

        for i, page in enumerate(PAGES):
            with cols[i]:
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

    c1, c2 = st.columns(2, gap="medium")

    with c1:
        if st.button(
            "Input Hasil Panen →",
            type="primary",
            key="hero_input",
            use_container_width=True
        ):
            change_page("Input Hasil Panen")

    with c2:
        if st.button(
            "Lihat Harga Pasar",
            key="hero_market",
            use_container_width=True
        ):
            change_page("Harga Pasar")


def render_categories(data):
    listings = data["listings"]

    products = (
        listings["product"].fillna("").astype(str).str.lower()
        if "product" in listings.columns
        else pd.Series([], dtype=str)
    )

    html("""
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

    columns = st.columns(len(available_categories), gap="small")

    for col, category in zip(columns, available_categories):
        count = category_counts[category]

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
                "Lihat Harga →",
                key=f"category_{category}",
                use_container_width=True
            ):
                change_page("Harga Pasar")


def market_average(data):
    market = data.get("market", pd.DataFrame())

    prod_col = find_col(market, ["product", "commodity", "komoditas", "nama_komoditas"])
    price_col = find_col(market, ["price_per_kg", "market_price", "price", "harga",
                                  "harga_per_kg", "avg_price"])

    if market.empty or not prod_col or not price_col:
        return {}

    prices = pd.to_numeric(market[price_col], errors="coerce")

    return prices.groupby(market[prod_col].astype(str)).mean().to_dict()


def render_featured_products(data):
    listings = data["listings"]
    averages = market_average(data)

    html("""
    <div class="eyebrow">Referensi Penawaran</div>
    <div class="category-grid-title">Contoh Penawaran Hasil Panen</div>
    <p class="section-copy">
         Lihat harga penawaran dari petani lain sebagai referensi
         sebelum menentukan harga jual hasil panen Anda.
         Data yang ditampilkan merupakan data simulasi.
    </p>
    """)

    if listings.empty:
        st.info("Belum ada data pembanding yang tersedia.")
        return

    products = listings.head(6)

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

    <div class="stats-note">
        Statistik demonstrasi berdasarkan dataset sintetis.
    </div>
    """)


def render_home_cta():
    html("""
    <div class="home-cta">
        <div class="eyebrow">Grow with TaniLink</div>
        <h2>Connecting Farmers<br>to Better Opportunities.</h2>
        <p>
            Temukan peluang pasar, bandingkan informasi harga,
            dan kembangkan potensi hasil pertanian bersama TaniLink.
        </p>
    </div>
    """)

    if st.button("Input Hasil Panen →", type="primary", key="home_cta"):
        change_page("Input Hasil Panen")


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
                "Bersedia mengantar hasil panen ke pembeli",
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
            key="go_market",
            use_container_width=True
        ):
            change_page("Harga Pasar")

        if n2.button(
            "Lihat Profil Pembeli →",
            key="go_segment",
            use_container_width=True
        ):
            change_page("Profil Pembeli")

        if n3.button(
            "Lihat Peluang Transaksi →",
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
    farmer_notice()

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

    listings, requests = data["listings"], data["requests"]
    interactions, market = data["interactions"], data["market"].copy()

    with st.container(border=True, key="sec_market"):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Data hasil panen", fmt_int(len(listings)))
        m2.metric("Petani terdata", fmt_int(len(data["suppliers"])))
        m3.metric("Permintaan buyer", fmt_int(len(requests)))
        m4.metric("Tingkat deal", f"{deal_rate(interactions):.1f}%")

        left, right = st.columns(2, gap="large")

        with left:
            st.markdown("#### Stok tersedia per komoditas (kg)")
            if {"product", "quantity_kg"} <= set(listings.columns):
                vol = (listings.groupby("product", as_index=False)["quantity_kg"].sum()
                       .sort_values("quantity_kg", ascending=False))

                st.altair_chart(
                    alt.Chart(vol).mark_bar(
                        color="#245B43",
                        cornerRadiusEnd=5
                    ).encode(
                        x=alt.X(
                            "quantity_kg:Q",
                            title=None,
                            axis=alt.Axis(format=",.0f", grid=True)
                        ),
                        y=alt.Y(
                            "product:N",
                            sort="-x",
                            title=None
                        ),
                        tooltip=[
                            "product",
                            alt.Tooltip("quantity_kg:Q", format=",.0f")
                        ],
                    ).properties(
                        height=max(220, 32 * len(vol)),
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
            else:
                st.caption("Kolom product / quantity_kg belum tersedia.")

        with right:
            st.markdown("#### Tingkat deal per tipe buyer (%)")
            if ("matched" in interactions.columns and "request_id" in interactions.columns
                    and {"request_id", "buyer_type"} <= set(requests.columns)):
                tmp = interactions.merge(requests[["request_id", "buyer_type"]],
                                         on="request_id", how="left")
                tmp["matched"] = to01(tmp["matched"])
                rate = (tmp.groupby("buyer_type", as_index=False)["matched"].mean()
                        .assign(rate=lambda d: (d["matched"] * 100).round(1)))

                st.altair_chart(
                    alt.Chart(rate).mark_bar(
                        color="#D8B56D",
                        cornerRadiusEnd=5
                    ).encode(
                        x=alt.X(
                            "rate:Q",
                            title=None,
                            axis=alt.Axis(grid=True, format=".0f")
                        ),
                        y=alt.Y("buyer_type:N", sort="-x", title=None),
                        tooltip=["buyer_type", "rate"],
                    ).properties(
                        height=max(220, 32 * len(rate)),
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
            else:
                st.caption("Data interaksi belum bisa digabung dengan tipe buyer.")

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
                    default = options.index(farmer["product"]) if farmer["product"] in options else 0
                    chosen = st.selectbox(
                        "Komoditas pembanding", options, index=default,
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
                        st.metric(
                            "Harga Anda",
                            rupiah(farmer["price_per_kg"]),
                            delta=(
                                f"{(farmer['price_per_kg'] / avg - 1) * 100:+.0f}% vs pasar"
                                if avg else None
                            ),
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

        # Modul Harga Wajar (Anggota 2): tampil di bawah jika sudah ada.
        use_module("tab_harga", farmer)


# =========================================================
# SEGMEN BUYER
# =========================================================

@st.cache_data(show_spinner=False)
def load_buyer_segments_for_app():
    """Ambil hasil clustering dari modul ML milik anggota tim."""
    from src.ml_segments import get_buyer_segments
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


def render_segments(data, farmer):
    section_head(
        "Segmen buyer",
        "Siapa yang paling cocok<br>membeli panen Anda?",
        "Analisis karakteristik buyer berdasarkan pola permintaan, volume, transaksi, dan repeat order.",
    )
    farmer_notice()

    try:
        with st.spinner("Memuat hasil segmentasi buyer..."):
            result = load_buyer_segments_for_app()
    except Exception as exc:
        st.error("Modul segmentasi buyer belum berhasil dimuat.")
        st.caption("Periksa file src/ml_segments.py dan fungsi get_buyer_segments().")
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
    farmer_notice()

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
    farmer_notice()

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
# FOOTER + MAIN
# =========================================================

def render_footer():
    html("""
    <div class="footer">
        <div>
            <b style="color:#245B43">TaniLink</b>
            · Connecting Agriculture to Opportunity
        </div>
        <div>© 2026 TaniLink · Prototype demonstration · Synthetic data</div>
    </div>
    """)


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

    render_brand()
    render_nav()

    current = st.session_state["current_page"]
    farmer = get_farmer(data)

    if current == "Beranda":
        render_hero()
        render_categories(data)
        render_featured_products(data)
        render_stats(data)
        render_home_cta()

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

    render_footer()


if __name__ == "__main__":
    main()