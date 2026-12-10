'''
Entrypoint aplikasi web TaniLink (1-Page Sticky-Navbar Layout, Tanpa Sidebar).

Menempatkan form input hasil panen langsung di halaman utama (ramah mobile)
serta membedakan seluruh kanvas tiap bagian dengan warna latar masing-masing.
'''

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

PROCESSED_DIR = Path(__file__).resolve().parent / 'data' / 'processed'

st.set_page_config(
    page_title='TaniLink - Asisten Pemasaran Panen Petani',
    page_icon='🌾',
    layout='wide',
    initial_sidebar_state='collapsed',
)


def _inject_styles():
    '''Pasang CSS untuk navbar sticky, smooth scroll, dan warna kanvas penuh tiap bagian.'''
    st.markdown(
        '''
        <style>
        html {
            scroll-behavior: smooth;
        }
        [data-testid="collapsedControl"], section[data-testid="stSidebar"] {
            display: none;
        }
        .block-container {
            padding-top: 4rem !important;
        }
        .tanilink-navbar {
            position: sticky;
            top: 3.5rem;
            z-index: 999;
            background-color: #143625;
            padding: 0.75rem 1.25rem;
            border-radius: 10px;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            margin-bottom: 1rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
        }
        .tanilink-brand {
            color: #ffffff;
            font-weight: 700;
            font-size: 1.1rem;
        }
        .tanilink-links {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .tanilink-links a {
            color: #e8f5e9;
            text-decoration: none;
            font-size: 0.88rem;
            font-weight: 600;
            padding: 0.35rem 0.7rem;
            border-radius: 6px;
            background-color: rgba(255, 255, 255, 0.10);
        }
        .tanilink-links a:hover {
            background-color: rgba(255, 255, 255, 0.24);
            color: #ffffff;
        }
        .section-anchor {
            scroll-margin-top: 7.5rem;
        }

        .st-key-sec_input {
            background-color: rgba(100, 116, 139, 0.16) !important;
            border: 2px solid #64748b !important;
            border-radius: 14px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 1.25rem !important;
        }
        .st-key-sec_overview {
            background-color: rgba(46, 125, 50, 0.16) !important;
            border: 2px solid #4caf50 !important;
            border-radius: 14px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 1.25rem !important;
        }
        .st-key-sec_segment {
            background-color: rgba(2, 136, 209, 0.16) !important;
            border: 2px solid #29b6f6 !important;
            border-radius: 14px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 1.25rem !important;
        }
        .st-key-sec_matcher {
            background-color: rgba(142, 36, 170, 0.16) !important;
            border: 2px solid #ab47bc !important;
            border-radius: 14px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 1.25rem !important;
        }
        .st-key-sec_chatbot {
            background-color: rgba(0, 137, 123, 0.16) !important;
            border: 2px solid #26a69a !important;
            border-radius: 14px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 1.25rem !important;
        }
        </style>
        ''',
        unsafe_allow_html=True,
    )


def _render_navbar():
    '''Tampilkan header navbar atas yang dapat diklik untuk scroll ke tiap bagian.'''
    st.markdown(
        '''
        <div class="tanilink-navbar">
            <span class="tanilink-brand">🌾 TaniLink</span>
            <div class="tanilink-links">
                <a href="#overview">Analitik</a>
                <a href="#input-panen">Input Panen</a>
                <a href="#segmen">Segmen Buyer</a>
                <a href="#cocok">Cari Buyer &amp; What-If</a>
                <a href="#chatbot">Chatbot Asisten</a>
            </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def _render_inpage_input():
    '''Bangun form input hasil panen petani langsung di halaman utama.'''
    st.markdown('<div id="input-panen" class="section-anchor"></div>', unsafe_allow_html=True)
    with st.container(border=True, key='sec_input'):
        st.subheader('Input Hasil Panen Anda')

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            product = st.selectbox(
                'Komoditas',
                ['Cabai Merah Besar', 'Bawang Merah', 'Jagung Pipilan', 'Gabah Kering Panen', 'Tomat'],
            )
        with c2:
            grade = st.radio('Grade Mutu', ['A', 'B', 'C'], index=1, horizontal=True)
        with c3:
            area = st.selectbox(
                'Wilayah Jawa Timur',
                [
                    'Malang', 'Kediri', 'Blitar', 'Probolinggo', 'Nganjuk',
                    'Banyuwangi', 'Jember', 'Batu', 'Lumajang', 'Pasuruan', 'Tuban',
                ],
                index=1,
            )
        with c4:
            packaging = st.selectbox(
                'Kemasan',
                [
                    'Keranjang Bambu Berventilasi', 'Keranjang Plastik', 'Kardus Berlubang',
                    'Karung Jaring', 'Karung Plastik 50 kg', 'Karung Goni',
                    'Karung Jumbo', 'Peti Kayu', 'Curah Pikap',
                ],
            )

        c5, c6, c7 = st.columns([2, 2, 2])
        with c5:
            quantity_kg = st.number_input('Jumlah Stok (kg)', min_value=50, max_value=10000, value=400, step=50)
        with c6:
            price_per_kg = st.number_input('Harga Jual Anda (Rp/kg)', min_value=1000, max_value=100000, value=30000, step=500)
        with c7:
            st.write('')
            can_deliver = st.checkbox('Sanggup antar ke lokasi buyer', value=False)

    return {
        'product': product,
        'quantity_kg': quantity_kg,
        'grade': grade,
        'price_per_kg': price_per_kg,
        'area': area,
        'packaging': packaging,
        'can_deliver': can_deliver,
    }


@st.cache_data
def _load_overview_data():
    '''Muat data bersih untuk bagian Analitik Pasar.'''
    listings = pd.read_csv(PROCESSED_DIR / 'listings_clean.csv')
    buyers = pd.read_csv(PROCESSED_DIR / 'buyers_clean.csv')
    interactions = pd.read_csv(PROCESSED_DIR / 'interactions_clean.csv')
    requests = pd.read_csv(PROCESSED_DIR / 'buyer_requests_clean.csv')
    return listings, buyers, interactions, requests


def _render_overview_section():
    '''Bagian 1: Overview & Analitik Pasar Sintetis (Anggota 1).'''
    st.markdown('<div id="overview" class="section-anchor"></div>', unsafe_allow_html=True)
    with st.container(border=True, key='sec_overview'):
        st.subheader('Analitik Pasar Sintetis')
        listings, buyers, interactions, requests = _load_overview_data()

        deal_rate = interactions['matched'].mean() * 100
        c1, c2, c3, c4 = st.columns(4)
        c1.metric('Total Listing Panen', f'{len(listings):,}')
        c2.metric('Total Buyer Terdaftar', f'{len(buyers):,}')
        c3.metric('Permintaan Aktif', f'{len(requests):,}')
        c4.metric('Rata-rata Tingkat Deal', f'{deal_rate:.1f}%')

        col_l, col_r = st.columns(2)
        with col_l:
            st.caption('Total Volume Stok Tersedia per Komoditas (kg)')
            vol_by_prod = listings.groupby('product')['quantity_kg'].sum().sort_values(ascending=False)
            st.bar_chart(vol_by_prod)
        with col_r:
            st.caption('Tingkat Keberhasilan Deal per Tipe Buyer (%)')
            merged_deal = (
                interactions.merge(requests[['request_id', 'buyer_type']], on='request_id', how='left')
                .groupby('buyer_type')['matched']
                .mean()
                .mul(100)
                .round(1)
            )
            st.bar_chart(merged_deal)


def _render_segments_placeholder(farmer_input):
    '''Bagian 2: Preview UI Segmentasi Buyer berbasis panen petani, profil 0-1, & kutipan nyata.'''
    st.markdown('<div id="segmen" class="section-anchor"></div>', unsafe_allow_html=True)
    with st.container(border=True, key='sec_segment'):
        st.subheader('Tipe & Karakter Buyer di Jawa Timur (Preview UI)')
        st.caption(
            f'**Panen Anda:** {int(farmer_input["quantity_kg"]):,} kg {farmer_input["product"]}, '
            f'Grade {farmer_input["grade"]}, {farmer_input["area"]} - diurutkan berdasarkan kesesuaian.'
        )

        grade_rank = {'A': 3, 'B': 2, 'C': 1}
        f_qty = int(farmer_input['quantity_kg'])
        f_grade = grade_rank.get(str(farmer_input['grade']), 2)
        f_deliver = bool(farmer_input['can_deliver'])

        raw_segments = [
            {
                'name': 'UMKM Fokus Mutu & Kemasan',
                'desc': 'Pembeli olahan rutin yang mengutamakan kesegaran dan kemasan rapi.',
                'share_pct': 24,
                'hist_match_rate': 52,
                'n_hist': 480,
                'typical_qty': 550,
                'min_grade': 'B',
                'median_max_price': 31000,
                'needs_delivery': True,
                'buyer_type': 'UMKM Olahan',
                'traits': ['Tempo 1-7 hari', 'Min. Grade B', 'Butuh antar/kemasan rapi'],
                'norm_profile': {'Volume': 0.40, 'Harga Maks': 0.78, 'Cepat Bayar': 0.65, 'Ketat Mutu': 0.80, 'Match Rate': 0.85},
            },
            {
                'name': 'Pasar Induk Volume Besar',
                'desc': 'Pedagang pasar besar yang menyerap stok banyak dengan bayar cepat.',
                'share_pct': 34,
                'hist_match_rate': 48,
                'n_hist': 680,
                'typical_qty': 1250,
                'min_grade': 'C',
                'median_max_price': 28000,
                'needs_delivery': False,
                'buyer_type': 'Pasar Induk',
                'traits': ['Bayar 0-3 hari', 'Terima Grade B/C', 'Sensitif harga'],
                'norm_profile': {'Volume': 0.82, 'Harga Maks': 0.45, 'Cepat Bayar': 0.92, 'Ketat Mutu': 0.35, 'Match Rate': 0.76},
            },
            {
                'name': 'Grosir Jemput Desa',
                'desc': 'Distributor besar yang sering menjemput langsung jika muatan cukup.',
                'share_pct': 28,
                'hist_match_rate': 44,
                'n_hist': 540,
                'typical_qty': 1650,
                'min_grade': 'B',
                'median_max_price': 29000,
                'needs_delivery': False,
                'buyer_type': 'Grosir',
                'traits': ['Jemput di desa', 'Tempo 0-7 hari', 'Volume besar'],
                'norm_profile': {'Volume': 0.95, 'Harga Maks': 0.58, 'Cepat Bayar': 0.72, 'Ketat Mutu': 0.60, 'Match Rate': 0.68},
            },
            {
                'name': 'Restoran Premium Tepat Waktu',
                'desc': 'Restoran/katering dengan harga beli tinggi namun syarat Grade A ketat.',
                'share_pct': 14,
                'hist_match_rate': 39,
                'n_hist': 299,
                'typical_qty': 260,
                'min_grade': 'A',
                'median_max_price': 33500,
                'needs_delivery': True,
                'buyer_type': 'Restoran/Katering',
                'traits': ['Wajib Grade A', 'Wajib antar', 'Tempo 3-14 hari'],
                'norm_profile': {'Volume': 0.22, 'Harga Maks': 0.95, 'Cepat Bayar': 0.35, 'Ketat Mutu': 0.98, 'Match Rate': 0.55},
            },
        ]

        for seg in raw_segments:
            fit = 0
            if f_grade >= grade_rank[seg['min_grade']]:
                fit += 2
            if f_qty >= seg['typical_qty'] * 0.6:
                fit += 1
            if (not seg['needs_delivery']) or f_deliver:
                fit += 1
            seg['fit_score'] = fit

        segments_sorted = sorted(raw_segments, key=lambda s: (s['fit_score'], s['hist_match_rate']), reverse=True)

        cols = st.columns(4)
        for idx, seg in enumerate(segments_sorted):
            tag = 'Paling Cocok' if idx == 0 else ('Alternatif' if seg['fit_score'] >= 3 else 'Penyesuaian')
            with cols[idx]:
                with st.container(border=True):
                    st.markdown(f'**{seg["name"]}**')
                    st.caption(f'{tag} • {seg["share_pct"]}% buyer')
                    st.caption(f'Hist. match: **{seg["hist_match_rate"]}%** (n={seg["n_hist"]})')

        st.caption('Profil Karakter Segmen (Skala Ternormalisasi 0–1)')
        prof_df = pd.DataFrame({s['name']: s['norm_profile'] for s in segments_sorted}).T.reset_index()
        prof_long = prof_df.melt(id_vars='index', var_name='Aspek', value_name='Skor')
        prof_long = prof_long.rename(columns={'index': 'Segmen'})
        chart = (
            alt.Chart(prof_long)
            .mark_bar()
            .encode(
                x=alt.X('Segmen:N', axis=alt.Axis(labelAngle=0, labelLimit=180, title=None)),
                y=alt.Y('Skor:Q', scale=alt.Scale(domain=[0, 1]), title='Skor (0–1)'),
                xOffset='Aspek:N',
                color=alt.Color('Aspek:N', legend=alt.Legend(orient='bottom', title=None)),
                tooltip=['Segmen', 'Aspek', 'Skor'],
            )
            .properties(height=280)
        )
        st.altair_chart(chart, use_container_width=True)

        seg_names = [s['name'] for s in segments_sorted]
        selected_name = st.selectbox('Pilih Segmen untuk Bandingkan dengan Panen Anda:', seg_names)
        sel = next(s for s in segments_sorted if s['name'] == selected_name)

        _, _, _, requests_df = _load_overview_data()
        seg_reqs = requests_df[requests_df['buyer_type'] == sel['buyer_type']]

        f_price = int(farmer_input['price_per_kg'])
        comp_rows = [
            {
                'Aspek': 'Volume (kg)',
                'Panen Anda': f'{f_qty:,} kg',
                'Tipikal Segmen': f'~{sel["typical_qty"]:,} kg',
                'Status': 'Cocok' if f_qty >= sel['typical_qty'] * 0.6 else 'Stok Kurang',
            },
            {
                'Aspek': 'Mutu (Grade)',
                'Panen Anda': f'Grade {farmer_input["grade"]}',
                'Tipikal Segmen': f'Min. Grade {sel["min_grade"]}',
                'Status': 'Cocok' if f_grade >= grade_rank[sel['min_grade']] else 'Grade Kurang',
            },
            {
                'Aspek': 'Harga (Rp/kg)',
                'Panen Anda': f'Rp {f_price:,}',
                'Tipikal Segmen': f'Maks ~Rp {sel["median_max_price"]:,}',
                'Status': 'Cocok' if f_price <= sel['median_max_price'] else 'Di Atas Batas',
            },
            {
                'Aspek': 'Pengantaran',
                'Panen Anda': 'Bisa Antar' if f_deliver else 'Ambil di Desa',
                'Tipikal Segmen': 'Wajib Antar' if sel['needs_delivery'] else 'Bisa Jemput',
                'Status': 'Cocok' if (not sel['needs_delivery'] or f_deliver) else 'Butuh Armada',
            },
        ]

        sample_reqs = seg_reqs[seg_reqs['product'] == farmer_input['product']].head(4)
        if len(sample_reqs) < 4:
            sample_reqs = seg_reqs.head(4)

        col_tbl_l, col_tbl_r = st.columns(2)
        with col_tbl_l:
            st.caption('Perbandingan Panen Anda vs Segmen Ini')
            st.dataframe(pd.DataFrame(comp_rows), hide_index=True, use_container_width=True, height=178)
        with col_tbl_r:
            st.caption('Contoh Permintaan Buyer di Segmen Ini')
            st.dataframe(
                sample_reqs[['request_id', 'buyer_type', 'target_area', 'needed_kg', 'min_grade', 'max_price_per_kg']],
                hide_index=True,
                use_container_width=True,
                height=178,
            )

        with st.expander('Peta Teknis Cluster (2D PCA - Untuk Analis)'):
            st.caption('k = 4 | Silhouette Score (placeholder): 0.xx - pemisahan pada data sintetis bisa tumpang tindih.')
            dummy_pca = pd.DataFrame({
                'PCA_1': [-2.1, -1.8, -2.4, -1.5, 0.4, 0.8, 0.2, 0.6, 2.1, 2.5, 1.9, 2.3, -0.3, 0.1, -0.5, 0.3],
                'PCA_2': [1.4, 1.9, 1.1, 1.6, 2.0, 2.4, 1.7, 2.2, -0.8, -1.2, -0.5, -1.0, -1.8, -2.1, -1.5, -1.9],
                'Segmen': (
                    ['Pasar Induk Volume Besar'] * 4
                    + ['UMKM Fokus Mutu & Kemasan'] * 4
                    + ['Restoran Premium Tepat Waktu'] * 4
                    + ['Grosir Jemput Desa'] * 4
                ),
            })
            st.scatter_chart(dummy_pca, x='PCA_1', y='PCA_2', color='Segmen')


def _render_matcher_placeholder(farmer_input):
    '''Bagian 3: Preview Dummy UI untuk ML 3 Peluang Deal, What-If, & Terima Pesanan (Anggota 4).'''
    st.markdown('<div id="cocok" class="section-anchor"></div>', unsafe_allow_html=True)
    with st.container(border=True, key='sec_matcher'):
        st.subheader('Daftar Permintaan Buyer & Simulasi What-If (Preview Dummy UI)')
        st.caption('Tampilan simulasi UI - skor peluang deal di bawah masih dummy sebelum modul Anggota 4 selesai.')

        if 'accepted_requests' not in st.session_state:
            st.session_state.accepted_requests = []

        st.markdown('##### Simulasi What-If Sebelum Mengajukan Penawaran')
        col_w1, col_w2 = st.columns(2)
        base_price = int(farmer_input['price_per_kg'])
        base_ventilated = 'Keranjang' in str(farmer_input['packaging'])

        with col_w1:
            sim_price = st.slider(
                'Coba Sesuaikan Harga Jual (Rp/kg)',
                min_value=max(1000, int(base_price * 0.7)),
                max_value=int(base_price * 1.3),
                value=base_price,
                step=500,
            )
            sim_pay_days = st.slider(
                'Toleransi Tempo Pembayaran (0 = Tunai, hari)',
                min_value=0,
                max_value=14,
                value=0,
                step=1,
            )
        with col_w2:
            st.write('')
            sim_deliver = st.checkbox(
                'Simulasi: Sediakan Armada Antar (Pikap)',
                value=bool(farmer_input['can_deliver']),
            )
            sim_ventilated = st.checkbox(
                'Simulasi: Gunakan Kemasan Berventilasi (Keranjang)',
                value=base_ventilated,
            )

        price_bonus = 6 if sim_price < base_price else (-5 if sim_price > base_price else 0)
        deliver_bonus = 7 if (sim_deliver and not farmer_input['can_deliver']) else 0
        pkg_bonus = 5 if (sim_ventilated and not base_ventilated) else 0
        pay_bonus = 4 if sim_pay_days >= 3 else 0
        total_bonus = price_bonus + deliver_bonus + pkg_bonus + pay_bonus

        dummy_requests = [
            {
                'request_id': 'REQ-041',
                'buyer_name': f'UMKM Olahan {farmer_input["area"]} #2',
                'buyer_type': 'UMKM Olahan',
                'target_area': farmer_input['area'],
                'needed_kg': max(150, int(farmer_input['quantity_kg'] * 0.75)),
                'min_grade': farmer_input['grade'],
                'max_price': int(base_price * 1.05),
                'delivery': 'Wajib Antar',
                'base_prob': 82,
                'pos': ['Komoditas & kemasan berventilasi cocok', 'Stok mencukupi kebutuhan'],
                'neg': ['Butuh antar ke gudang buyer'] if not sim_deliver else [],
            },
            {
                'request_id': 'REQ-108',
                'buyer_name': 'Lapak Segar Malang #1',
                'buyer_type': 'Pasar Induk',
                'target_area': 'Malang',
                'needed_kg': farmer_input['quantity_kg'],
                'min_grade': 'B',
                'max_price': base_price,
                'delivery': 'Bisa Jemput',
                'base_prob': 75,
                'pos': ['Bisa jemput langsung di desa', 'Grade memenuhi standar pasar induk'],
                'neg': ['Jarak antar kabupaten ~95 km'],
            },
            {
                'request_id': 'REQ-219',
                'buyer_name': 'Grosir Pangan Kediri #3',
                'buyer_type': 'Grosir',
                'target_area': 'Kediri',
                'needed_kg': farmer_input['quantity_kg'] + 150,
                'min_grade': 'B',
                'max_price': int(base_price * 0.96),
                'delivery': 'Bisa Jemput',
                'base_prob': 64,
                'pos': ['Pembayaran tunai saat serah terima'],
                'neg': ['Kebutuhan lebih besar 150 kg dari stok Anda'],
            },
        ]

        for req in dummy_requests:
            prob = max(15, min(98, req['base_prob'] + total_bonus))
            delta_prob = prob - req['base_prob']
            with st.container(border=True):
                c_info, c_score, c_btn = st.columns([4, 2, 2])
                with c_info:
                    st.markdown(f'**{req["buyer_name"]}** (`{req["request_id"]}` • {req["buyer_type"]})')
                    st.write(
                        f'Area: **{req["target_area"]}** | Butuh: **{req["needed_kg"]} kg** | '
                        f'Min. Grade: **{req["min_grade"]}** | Anggaran maks: **Rp {req["max_price"]:,}/kg** | {req["delivery"]}'
                    )
                    pos_txt = ' • '.join(f'(+) {p}' for p in req['pos'])
                    neg_txt = ' • '.join(f'(-) {n}' for n in req['neg'])
                    st.caption(f'{pos_txt}  {neg_txt}')
                with c_score:
                    st.metric(
                        'Peluang Deal',
                        f'{prob}%',
                        delta=f'{delta_prob:+d}% (What-If)' if delta_prob != 0 else None,
                    )
                with c_btn:
                    st.write('')
                    already = req['request_id'] in st.session_state.accepted_requests
                    if already:
                        st.success('Penawaran Terkirim')
                    elif st.button('Terima / Ajukan', key=f'btn_accept_{req["request_id"]}'):
                        st.session_state.accepted_requests.append(req['request_id'])
                        st.rerun()

        if st.session_state.accepted_requests:
            st.success(
                f'Demo Konfirmasi: Anda mengajukan penawaran ke {", ".join(st.session_state.accepted_requests)} '
                '(Data sintetis untuk demonstrasi).'
            )


def _render_chatbot_placeholder(farmer_input):
    '''Bagian 4: Preview Dummy UI untuk RAG Chatbot Asisten Petani (Anggota 5).'''
    st.markdown('<div id="chatbot" class="section-anchor"></div>', unsafe_allow_html=True)
    with st.container(border=True, key='sec_chatbot'):
        st.subheader('Chatbot Asisten Petani (Preview Dummy UI)')
        st.caption('Tampilan simulasi UI - balasan & sitasi di bawah masih dummy sebelum modul RAG Anggota 5 selesai.')

        if 'dummy_chat' not in st.session_state:
            st.session_state.dummy_chat = [
                {
                    'role': 'user',
                    'text': f'Kenapa UMKM Olahan {farmer_input["area"]} #2 cocok dengan {farmer_input["product"]} saya, dan apa yang harus disiapkan?',
                },
                {
                    'role': 'assistant',
                    'text': (
                        f'Berdasarkan simulasi skor ML, **UMKM Olahan {farmer_input["area"]} #2 (REQ-041)** cocok karena stok Anda '
                        f'({farmer_input["quantity_kg"]} kg) mencukupi kebutuhan mereka dan kemasan **{farmer_input["packaging"]}** '
                        'membantu menjaga kesegaran selama pengiriman.\n\n'
                        '**Persiapan yang disarankan:**\n'
                        '- Pastikan sortir sesuai Grade '
                        f'{farmer_input["grade"]} sebelum muat agar tidak ditolak saat bongkar.\n'
                        '- Koordinasikan pikap desa jika buyer mewajibkan pengantaran ke gudang.'
                    ),
                    'citations': [
                        f'[REQ-041 | buyer_request] UMKM Olahan {farmer_input["area"]} #2 mencari {farmer_input["product"]} minimal Grade {farmer_input["grade"]}.',
                        f'[GUIDE-002 | commodity_guide] Standar mutu & penanganan pascapanen {farmer_input["product"]} Grade {farmer_input["grade"]}.',
                        '[INT-0184 | transaction_feedback] Deal selesai: panen segar & kemasan berventilasi aman.',
                    ],
                },
            ]

        for msg in st.session_state.dummy_chat:
            with st.chat_message(msg['role']):
                st.markdown(msg['text'])
                if msg.get('citations'):
                    with st.expander('Sumber yang Digunakan (Sitasi RAG)'):
                        for cit in msg['citations']:
                            st.caption(f'- {cit}')

        with st.form('chatbot_preview_form', clear_on_submit=True):
            user_q = st.text_input('Tanyakan tentang syarat buyer, standar grade, atau kemasan:')
            submitted = st.form_submit_button('Kirim Pertanyaan')
            if submitted and user_q.strip():
                st.session_state.dummy_chat.append({'role': 'user', 'text': user_q})
                st.session_state.dummy_chat.append({
                    'role': 'assistant',
                    'text': (
                        f'(Preview Dummy) Untuk pertanyaan Anda tentang *{user_q}* pada komoditas **{farmer_input["product"]}** '
                        f'di **{farmer_input["area"]}**, asisten RAG nantinya akan merangkum jawaban dari ChromaDB dan Gemini API.'
                    ),
                    'citations': [
                        f'[GUIDE-001 | commodity_guide] Acuan mutu & pengemasan {farmer_input["product"]}.',
                        '[REQ-041 | buyer_request] Catatan kebutuhan dan syarat pengiriman buyer.',
                    ],
                })
                st.rerun()


def main():
    _inject_styles()
    _render_navbar()
    st.warning('Data sintetis untuk demonstrasi. Bukan data transaksi nyata.')

    _render_overview_section()
    farmer_input = _render_inpage_input()
    _render_segments_placeholder(farmer_input)
    _render_matcher_placeholder(farmer_input)
    _render_chatbot_placeholder(farmer_input)


if __name__ == '__main__':
    main()