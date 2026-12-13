import streamlit as st
from src.ml_deal import rank_buyers, simulate_what_if

def render_tab(input_petani):
    ranking = rank_buyers(input_petani, top_k=5)
    buyers = ranking["buyers"]
    if not buyers:
        st.info("Belum ada permintaan buyer untuk komoditas ini.")
        return

    st.subheader("5 buyer dengan peluang deal tertinggi")
    for b in buyers:
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f"**{b['buyer_name']}** ({b['request_id']}, {b['buyer_type']})")
                st.write(
                    f"{b['area']} | butuh {b['needed_kg']:,} kg | "
                    f"min. grade {b['min_grade']} | maks Rp {b['max_price_per_kg']:,}/kg"
                )
                if b["positive_factors"]:
                    st.caption("(+) " + ", ".join(b["positive_factors"]))
                if b["negative_factors"]:
                    st.caption("(-) " + ", ".join(b["negative_factors"]))
            with right:
                st.metric("Peluang deal", f"{b['probability']}%")

    st.subheader("Simulasi What-If")
    labels = {f"{b['buyer_name']} ({b['request_id']})": b for b in buyers}
    buyer = labels[st.selectbox("Pilih buyer", list(labels))]

    base_price = int(input_petani["price_per_kg"])
    price = st.slider(
        "Harga jual (Rp/kg)", int(base_price * 0.7), int(base_price * 1.3),
        base_price, 100,
    )
    deliver = st.checkbox("Sediakan antar", value=input_petani["can_deliver"])
    term = st.slider(
        "Tempo pembayaran (hari, 0 = tunai)", 0, 14, buyer["payment_term_days"],
        key=f"term_{buyer['request_id']}",
    )

    kemasan = sorted({
        "Keranjang Bambu Berventilasi", "Keranjang Plastik", "Kardus Berlubang",
        "Karung Jaring", "Karung Plastik 50 kg", "Karung Goni", "Karung Jumbo",
        "Peti Kayu", "Curah Pikap", input_petani["packaging"],
    })
    
    packaging = st.selectbox(
        "Kemasan", kemasan, index=kemasan.index(input_petani["packaging"])
    )

    sim = simulate_what_if(
        input_petani, buyer["request_id"],
        {"price_per_kg": price, "can_deliver": deliver, "payment_term_days": term, "packaging": packaging},
    )
    st.metric(
        "Peluang deal setelah skenario",
        f"{sim['after']['probability']}%",
        delta=f"{sim['delta']:+.1f} poin",
    )
    st.caption("Data sintetis untuk demonstrasi. Bukan data transaksi nyata.")