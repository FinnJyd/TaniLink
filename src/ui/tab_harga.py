"""
Modul integrasi UI Estimasi Harga Wajar (Anggota 2) untuk halaman Harga Pasar di app.py.

Dipanggil otomatis oleh `app.py` melalui `use_module("tab_harga", farmer)`
dan meneruskan input petani ke `src.ml_price.predict_fair_price`.
"""

import altair as alt
import pandas as pd
import streamlit as st

from src.ml.ml_price import predict_fair_price


CSS_HARGA = """
<style>
.st-key-sec_market [data-testid="stMarkdownContainer"] h4,
.st-key-sec_market [data-testid="stMarkdownContainer"] strong {
    color: #245B43 !important;
    opacity: 1 !important;
}
.st-key-sec_market [data-testid="stMarkdownContainer"] p,
.st-key-sec_market [data-testid="stMarkdownContainer"] li {
    color: #2E3F34 !important;
    opacity: 1 !important;
}
.st-key-sec_market [data-testid="stCaptionContainer"],
.st-key-sec_market [data-testid="stCaptionContainer"] p {
    color: #52665B !important;
    opacity: 1 !important;
}
.st-key-sec_market [data-testid="stAlert"] {
    background-color: #EAF2EB !important;
    border: 1px solid #C9DCCB !important;
}
.st-key-sec_market [data-testid="stAlert"] p {
    color: #1E4D38 !important;
    font-weight: 500 !important;
    opacity: 1 !important;
}
.st-key-sec_market [data-testid="stMetricDelta"] {
    background-color: #EAF2EB !important;
    color: #245B43 !important;
    border-radius: 6px !important;
    padding: 2px 8px !important;
}
.st-key-sec_market [data-testid="stMetricDelta"] svg {
    fill: #245B43 !important;
}
</style>
"""


def render_tab(farmer_input):
    """Tampilkan hasil prediksi ML Harga Wajar di bawah ringkasan pasar pada app.py."""
    st.markdown(CSS_HARGA, unsafe_allow_html=True)
    st.divider()
    st.markdown("#### Estimasi Harga Wajar Panen (ML Regresi)")
    st.caption(
        f"Analisis untuk **{int(farmer_input['quantity_kg']):,} kg {farmer_input['product']}**, "
        f"Grade **{farmer_input['grade']}**, wilayah **{farmer_input['area']}**."
    )

    try:
        res = predict_fair_price(farmer_input)
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    farmer_price = int(farmer_input["price_per_kg"])

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.metric(
            label="Estimasi Harga Wajar",
            value=f"Rp {res['price_mid']:,}/kg",
            delta=f"Rp {res['price_low']:,} – Rp {res['price_high']:,}",
            delta_color="off",
        )
    with c2:
        st.metric(
            label=f"Harga Anda (Rp {farmer_price:,}/kg)",
            value=res["status"],
            delta=f"{res['diff_pct']:+.1f}% vs estimasi tengah",
            delta_color="normal" if res["status"] == "Kompetitif" else "inverse",
        )
    with c3:
        st.metric(
            label="Saran Harga Buka (Negosiasi)",
            value=f"Rp {res['recommended_opening_price']:,}/kg",
            delta=f"Buffer nego historis +{res['negotiation_margin_pct']:.1f}%",
            delta_color="off",
        )

    if res["status"] == "Kompetitif":
        banner_bg, banner_bd, banner_fg = "#EAF2EB", "#C9DCCB", "#1E4D38"
        banner_msg = "Harga jual Anda masuk rentang pasar yang wajar dan kompetitif."
    elif res["status"] == "Di Bawah Pasar":
        banner_bg, banner_bd, banner_fg = "#FFF8E6", "#E5C97B", "#6B4F0F"
        banner_msg = (
            f"Harga Anda di bawah batas bawah pasar. Anda berpeluang menaikkan harga "
            f"mendekati Rp {res['price_mid']:,}/kg."
        )
    else:
        banner_bg, banner_bd, banner_fg = "#FFF8E6", "#E5C97B", "#6B4F0F"
        banner_msg = (
            f"Harga Anda di atas batas wajar pasar. Pertimbangkan menyesuaikan ke kisaran "
            f"Rp {res['price_mid']:,}–Rp {res['recommended_opening_price']:,}/kg."
        )

    st.markdown(
        f'<div style="background:{banner_bg};border:1px solid {banner_bd};color:{banner_fg};'
        f'border-radius:10px;padding:12px 16px;font-weight:500;margin:8px 0 12px 0;">'
        f'{banner_msg}</div>',
        unsafe_allow_html=True,
    )

    col_drv, col_area = st.columns([2, 3], gap="large")
    with col_drv:
        st.markdown("**Faktor Penentu Harga Anda**")
        for item in res["top_drivers"]:
            st.markdown(f"- {item['feature']}")

    with col_area:
        st.markdown(f"**Acuan Harga {farmer_input['product']} per Wilayah (Rp/kg)**")
        area_df = pd.DataFrame(res["area_comparison"])
        if not area_df.empty:
            chart = (
                alt.Chart(area_df)
                .mark_bar(color="#245B43", cornerRadiusEnd=5)
                .encode(
                    x=alt.X("ref_price_per_kg:Q", title=None, axis=alt.Axis(format=",.0f", grid=True)),
                    y=alt.Y("area:N", sort="-x", title=None),
                    tooltip=["area", alt.Tooltip("ref_price_per_kg:Q", format=",.0f", title="Rp/kg")],
                )
                .properties(height=max(240, 24 * len(area_df)), background="#FFFFFF")
                .configure_view(fill="#FFFFFF", strokeOpacity=0)
                .configure_axis(
                    labelColor="#52665B",
                    titleColor="#245B43",
                    gridColor="#E8EEE9",
                    domainColor="#DCE5DD",
                )
            )
            st.altair_chart(chart, use_container_width=True)

