import streamlit as st
from src.ml.ml_deal import rank_buyers, simulate_what_if


def _deal_styles():
    """Menjaga teks halaman Peluang Transaksi tetap terbaca pada tema Streamlit."""
    st.markdown(
        """
        <style>
        /* Warna dasar teks pada halaman Peluang Transaksi */
        [data-testid="stAppViewContainer"] .stMarkdown,
        [data-testid="stAppViewContainer"] .stMarkdown p,
        [data-testid="stAppViewContainer"] .stMarkdown li,
        [data-testid="stAppViewContainer"] .stMarkdown span,
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p {
            color: #33443A !important;
            opacity: 1 !important;
        }

        /* Judul dan subjudul */
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4 {
            color: #245B43 !important;
            opacity: 1 !important;
        }

        /* Label seluruh widget */
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"],
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] label p {
            color: #294B3A !important;
            opacity: 1 !important;
        }

        /* Nilai dan label metric */
        [data-testid="stAppViewContainer"] [data-testid="stMetricValue"],
        [data-testid="stAppViewContainer"] [data-testid="stMetricValue"] *,
        [data-testid="stAppViewContainer"] [data-testid="stMetricLabel"],
        [data-testid="stAppViewContainer"] [data-testid="stMetricLabel"] * {
            color: #245B43 !important;
            opacity: 1 !important;
        }

        /* Nilai slider, input, dan pilihan */
        [data-testid="stAppViewContainer"] input,
        [data-testid="stAppViewContainer"] textarea,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] *,
        [data-testid="stAppViewContainer"] [data-testid="stSlider"] *,
        [data-testid="stAppViewContainer"] [data-testid="stCheckbox"] {
            opacity: 1 !important;
        }

        [data-testid="stAppViewContainer"] input,
        [data-testid="stAppViewContainer"] textarea,
        [data-testid="stAppViewContainer"] [data-baseweb="select"] {
            color: #263B30 !important;
        }

        /* Keterangan tambahan dibuat lebih gelap agar tidak samar */
        [data-testid="stAppViewContainer"] small,
        [data-testid="stAppViewContainer"] .stCaption {
            color: #52665A !important;
            opacity: 1 !important;
        }

        /* Kartu ranking buyer */
        [data-testid="stAppViewContainer"] [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: rgba(53, 105, 76, 0.28) !important;
        }

        /* Teks tombol */
        [data-testid="stAppViewContainer"] button {
            opacity: 1 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_tab(input_petani):
    _deal_styles()

    st.subheader("Peluang Transaksi")

    # Validasi input petani
    if not input_petani:
        st.warning("Silakan isi data hasil panen terlebih dahulu.")
        return

    # Ranking buyer
    try:
        ranking = rank_buyers(input_petani, top_k=5)
        buyers = ranking.get("buyers", []) if ranking else []

    except Exception as e:
        st.error("Gagal memuat ranking buyer.")
        with st.expander("Detail error"):
            st.exception(e)
        return

    if not buyers:
        st.info("Belum ada permintaan buyer untuk komoditas ini.")
        return

    # =================================================
    # 1. RANKING BUYER
    # =================================================
    st.subheader("5 Buyer dengan Peluang Deal Tertinggi")

    if "accepted_requests" not in st.session_state:
        st.session_state.accepted_requests = []

    for i, b in enumerate(buyers, start=1):
        with st.container(border=True):
            left, right, action_col = st.columns([4, 1, 1.5])

            with left:
                st.markdown(
                    f"**{i}. {b.get('buyer_name', 'Buyer')}** "
                    f"({b.get('request_id', '-')}, "
                    f"{b.get('buyer_type', '-')})"
                )

                st.write(
                    f"{b.get('area', '-')} | "
                    f"Butuh {b.get('needed_kg', 0):,} kg | "
                    f"Min. grade {b.get('min_grade', '-')} | "
                    f"Maks Rp {b.get('max_price_per_kg', 0):,}/kg"
                )

                positive = b.get("positive_factors") or []
                negative = b.get("negative_factors") or []

                if positive:
                    st.caption("(+) " + ", ".join(positive))

                if negative:
                    st.caption("(-) " + ", ".join(negative))

            with right:
                st.metric(
                    "Peluang deal",
                    f"{b.get('probability', 0)}%"
                )

            with action_col:
                st.write("")
                req_id = b.get("request_id", f"buyer_{i}")
                already = req_id in st.session_state.accepted_requests
                if already:
                    st.success("Penawaran Terkirim")
                elif st.button(
                    "Terima / Ajukan",
                    key=f"btn_accept_{req_id}",
                    use_container_width=True,
                ):
                    st.session_state.accepted_requests.append(req_id)
                    st.rerun()

    if st.session_state.accepted_requests:
        st.success(
            f"Demo Konfirmasi: Anda mengajukan penawaran ke "
            f"{', '.join(st.session_state.accepted_requests)} "
            "(Data sintetis untuk demonstrasi. Bukan data transaksi nyata.)"
        )

    # =================================================
    # 2. SIMULASI WHAT-IF
    # =================================================
    st.divider()
    st.subheader("Simulasi What-If")

    # Pilihan buyer
    labels = {
        f"{b.get('buyer_name', 'Buyer')} "
        f"({b.get('request_id', '-')})": b
        for b in buyers
    }

    selected = st.selectbox(
        "Pilih buyer",
        list(labels.keys()),
        key="deal_selected_buyer"
    )
    buyer = labels[selected]

    # Harga jual (perluas rentang agar mencakup batas harga buyer & harga pasar)
    base_price = int(input_petani.get("price_per_kg", 30000))
    buyer_max = int(buyer.get("max_price_per_kg", base_price) or base_price)
    min_price = max(1000, min(int(base_price * 0.7), int(buyer_max * 0.8)))
    max_price = max(min_price + 100, max(int(base_price * 1.3), int(buyer_max * 1.2)))
    default_price = min(max_price, max(min_price, base_price))

    price = st.slider(
        "Harga jual (Rp/kg)",
        min_value=min_price,
        max_value=max_price,
        value=default_price,
        step=100,
        key=f"deal_price_{buyer.get('request_id', 'buyer')}_{base_price}"
    )

    # Pengiriman
    deliver = st.checkbox(
        "Sediakan antar",
        value=bool(input_petani.get("can_deliver", False)),
        key="deal_deliver"
    )

    # Tempo pembayaran
    default_term = int(buyer.get("payment_term_days", 0))
    default_term = min(14, max(0, default_term))

    term = st.slider(
        "Tempo pembayaran (hari, 0 = tunai)",
        min_value=0,
        max_value=14,
        value=default_term,
        key=f"term_{buyer.get('request_id', 'buyer')}"
    )

    # Kemasan
    current_packaging = input_petani.get(
        "packaging",
        "Karung Plastik 50 kg"
    )

    kemasan = sorted({
        "Keranjang Bambu Berventilasi",
        "Keranjang Plastik",
        "Kardus Berlubang",
        "Karung Jaring",
        "Karung Plastik 50 kg",
        "Karung Goni",
        "Karung Jumbo",
        "Peti Kayu",
        "Curah Pikap",
        current_packaging
    })

    packaging = st.selectbox(
        "Jenis kemasan",
        kemasan,
        index=kemasan.index(current_packaging),
        key="deal_packaging"
    )

    # =================================================
    # 3. HITUNG SIMULASI
    # =================================================
    if st.button(
        "Hitung Peluang Deal",
        type="primary",
        use_container_width=True,
        key="calculate_deal"
    ):
        try:
            sim = simulate_what_if(
                input_petani,
                buyer["request_id"],
                {
                    "price_per_kg": price,
                    "can_deliver": deliver,
                    "payment_term_days": term,
                    "packaging": packaging
                }
            )

            after = sim["after"]
            probability = after["probability"]
            delta = sim["delta"]

            st.divider()
            st.markdown("### Hasil Simulasi")

            c1, c2 = st.columns(2)

            with c1:
                st.metric(
                    "Peluang deal setelah skenario",
                    f"{probability}%"
                )

            with c2:
                st.metric(
                    "Perubahan peluang",
                    f"{delta:+.1f} poin"
                )

            st.caption(
                "Data sintetis untuk demonstrasi. "
                "Bukan data transaksi nyata."
            )

        except Exception as e:
            st.error("Simulasi gagal dijalankan.")
            with st.expander("Detail error"):
                st.exception(e)
