
import importlib

import streamlit as st

KUNCI_RIWAYAT = "chat_history"
LABEL_SINTETIS = "Data sintetis untuk demonstrasi. Bukan data transaksi nyata."

# Nama modul kandidat untuk ML 3 (Anggota 4); dicoba berurutan, boleh belum ada.
MODUL_PELUANG_DEAL = ["ml_deal", "ml_interactions", "ml_classifier", "ml_rank"]

NAMA_JENIS_DOKUMEN = {
    "buyer_request": "Permintaan Buyer",
    "interaction_feedback": "Umpan Balik Transaksi",
    "commodity_guide": "Panduan Komoditas",
    "supplier_profile": "Profil Pemasok",
}

# Palet mengikuti app.py (DARK, GREEN, GOLD, MINT)
BADGE_GEMINI = (
    "background:#EAF2EB;color:#245B43;border:1px solid #245B43;"
    "padding:3px 11px;border-radius:20px;font-size:11px;font-weight:700;"
)
BADGE_FALLBACK = (
    "background:#FBF3DF;color:#8A6A1F;border:1px solid #D8B56D;"
    "padding:3px 11px;border-radius:20px;font-size:11px;font-weight:700;"
)


# CSS khusus kartu chat: teks gelap + bubble terang supaya terbaca di tema Streamlit gelap
CSS_CHAT = """
<style>
.st-key-sec_chat [data-testid="stMarkdownContainer"] p,
.st-key-sec_chat [data-testid="stMarkdownContainer"] li,
.st-key-sec_chat [data-testid="stMarkdownContainer"] strong,
.st-key-sec_chat [data-testid="stMarkdownContainer"] em,
.st-key-sec_chat [data-testid="stMarkdownContainer"] span:not(.tl-badge),
.st-key-sec_chat [data-testid="stCaptionContainer"],
.st-key-sec_chat [data-testid="stCaptionContainer"] p {
    color: #2E3F34 !important;
    opacity: 1 !important;
}
.st-key-sec_chat [data-testid="stCaptionContainer"] { color: #5F6F65 !important; }
.st-key-sec_chat [data-testid="stChatMessage"] {
    background: #F3F7F3 !important;
    border: 1px solid #E5EAE5; border-radius: 12px;
}
.st-key-sec_chat [data-testid="stExpander"] {
    background: #FFFFFF !important; border: 1px solid #E5EAE5 !important; border-radius: 10px;
}
.st-key-sec_chat [data-testid="stExpander"] summary,
.st-key-sec_chat [data-testid="stExpander"] summary p,
.st-key-sec_chat [data-testid="stExpander"] summary span {
    color: #245B43 !important; font-weight: 600 !important; opacity: 1 !important;
}
.st-key-sec_chat [data-testid="stExpander"] summary svg { fill: #245B43 !important; color: #245B43 !important; }
.st-key-sec_chat [data-testid="stAlert"] {
    background-color: #EAF2EB !important; border: 1px solid #C9DCCB !important;
}
.st-key-sec_chat [data-testid="stAlert"] p { color: #245B43 !important; }
</style>
"""


@st.cache_resource(show_spinner=False)
def _siapkan_rag():
    """Muat (atau bangun sekali) indeks ChromaDB. Di-cache agar tidak re-index tiap pesan."""
    from src.rag.rag_retriever import get_collection

    return get_collection().count()


@st.cache_data(show_spinner=False)
def _harga_wajar(farmer):
    """Estimasi harga wajar dari ML 1. Mengembalikan None jika model belum siap."""
    try:
        from src.ml.ml_price import predict_fair_price

        return predict_fair_price(farmer)
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def _segmen_buyer():
    """Ringkasan segmen dari ML 2 (di-cache karena KMeans dilatih tiap dipanggil)."""
    try:
        from src.ml.ml_segments import get_buyer_segments

        hasil = get_buyer_segments()
        ringkasan = hasil["cluster_summary_df"][
            ["cluster_label", "recommended_strategy", "buyer_count"]
        ]
        per_buyer = hasil["buyer_segments_df"][
            ["buyer_id", "cluster_label", "recommended_strategy"]
        ]
        return ringkasan, per_buyer
    except Exception:
        return None, None


@st.cache_data(show_spinner=False)
def _peringkat_buyer(farmer):
    """Peringkat buyer dari ML 3 (jika modul Anggota 4 sudah tersedia)."""
    for nama in MODUL_PELUANG_DEAL:
        try:
            fn = importlib.import_module(f"src.{nama}").rank_buyers
            hasil = fn(farmer, top_k=5)
            return hasil if isinstance(hasil, dict) else {"buyers": hasil}
        except Exception:
            continue
    return None


def _segmen_dari_peringkat(peringkat, per_buyer):
    """Cari segmen buyer teratas dari hasil peringkat (best effort, bisa None)."""
    if not isinstance(peringkat, dict) or per_buyer is None:
        return None
    top = peringkat.get("buyers") or peringkat.get("top_buyers") or peringkat.get("ranking") or []
    if not isinstance(top, list) or not top or not isinstance(top[0], dict):
        return None

    buyer_id = top[0].get("buyer_id")
    if not buyer_id and top[0].get("request_id"):
        # Cari buyer_id dari data permintaan yang sudah dimuat app.py
        requests = (st.session_state.get("platform_data") or {}).get("requests")
        try:
            baris = requests[requests["request_id"] == top[0]["request_id"]]
            if len(baris):
                buyer_id = baris["buyer_id"].iloc[0]
        except Exception:
            buyer_id = None
    if not buyer_id:
        return None

    cocok = per_buyer[per_buyer["buyer_id"] == buyer_id]
    if cocok.empty:
        return None
    return {
        "cluster_label": cocok["cluster_label"].iloc[0],
        "recommended_strategy": cocok["recommended_strategy"].iloc[0],
    }


def _bangun_ml_context(farmer):

    ctx = {"farmer_input": {
        "product": farmer.get("product"), "area": farmer.get("area"),
        "grade": farmer.get("grade"), "quantity_kg": farmer.get("quantity_kg"),
        "price_per_kg": farmer.get("price_per_kg"), "packaging": farmer.get("packaging"),
        "can_deliver": farmer.get("can_deliver"),
    }}

    # Hasil yang mungkin sudah disimpan modul tab lain (kunci: ml_context)
    tersimpan = st.session_state.get("ml_context")
    if isinstance(tersimpan, dict):
        for kunci in ("ranking", "what_if", "segment"):
            if tersimpan.get(kunci):
                ctx[kunci] = tersimpan[kunci]

    harga = _harga_wajar(farmer)
    if harga:
        ctx["price"] = harga

    ringkasan, per_buyer = _segmen_buyer()
    if ringkasan is not None:
        ctx["segment_overview"] = ringkasan.to_dict("records")

    if "ranking" not in ctx:
        peringkat = _peringkat_buyer(farmer)
        if peringkat:
            ctx["ranking"] = peringkat
    if "segment" not in ctx:
        segmen = _segmen_dari_peringkat(ctx.get("ranking"), per_buyer)
        if segmen:
            ctx["segment"] = segmen

    status = {
        "Harga wajar": "price" in ctx,
        "Segmen buyer": "segment" in ctx or "segment_overview" in ctx,
        "Peringkat buyer": "ranking" in ctx,
    }
    return ctx, status


def _badge_mode(mode):
    if mode == "gemini":
        st.markdown(f'<span class="tl-badge" style="{BADGE_GEMINI}">🟢 Mode: Gemini AI</span>', unsafe_allow_html=True)
    else:
        st.markdown(f'<span class="tl-badge" style="{BADGE_FALLBACK}">🟠 Mode: Fallback Lokal</span>', unsafe_allow_html=True)


def _tampilkan_sitasi(citations):
    if not citations:
        return
    with st.expander("📚 Sumber & Sitasi"):
        for c in citations:
            jenis = NAMA_JENIS_DOKUMEN.get(c.get("doc_type", ""), c.get("doc_type", "Dokumen"))
            st.markdown(f"**{jenis}** · `{c.get('id', '-')}` · {c.get('source', '-')}")
            st.caption(c.get("snippet", ""))


def _tampilkan_pesan(pesan):
    with st.chat_message(pesan["role"]):
        st.markdown(pesan["content"])
        if pesan["role"] == "assistant":
            _badge_mode(pesan.get("mode"))
            _tampilkan_sitasi(pesan.get("citations"))


def _info_konteks_ml(ctx, status):
    from src.rag.explainer import summarize_ml_context

    with st.expander("🔎 Konteks ML yang sedang dibaca asisten"):
        baris = summarize_ml_context(ctx)
        # Hanya tampilkan ringkasan; segmen umum cukup disebut jumlahnya agar tidak panjang
        baris = [b for b in baris if not b.startswith("Segmen buyer TaniLink:")]
        if "segment_overview" in ctx and "segment" not in ctx:
            baris.append(f"{len(ctx['segment_overview'])} segmen buyer TaniLink dikenali (gambaran umum).")
        for b in baris:
            st.markdown(f"- {b}")
        aktif = [k for k, v in status.items() if v]
        belum = [k for k, v in status.items() if not v]
        if aktif:
            st.caption("Aktif: " + ", ".join(aktif))
        if belum:
            st.caption("Belum tersedia: " + ", ".join(belum))

    if not any(status.values()):
        st.info(
            "Hasil analisis ML belum tersedia, jadi asisten menjawab berdasarkan dokumen "
            "TaniLink saja (panduan mutu, permintaan buyer, dan umpan balik transaksi). "
            "Isi **Input Hasil Panen** agar jawabannya lebih sesuai panen Anda."
        )


def _pertanyaan_cepat(farmer):
    produk = farmer.get("product", "hasil panen")
    daftar = [
        f"Berapa harga jual yang pas untuk {produk} saya?",
        "Buyer mana yang paling cocok dan apa strategi menjualnya?",
        f"Bagaimana tips pascapanen dan kemasan untuk {produk}?",
        "Apa keluhan buyer sebelumnya yang perlu saya waspadai?",
    ]
    st.caption("Pertanyaan cepat:")
    klik = None
    kolom = st.columns(2, gap="small")
    for i, teks in enumerate(daftar):
        if kolom[i % 2].button(teks, key=f"quick_prompt_{i}", use_container_width=True):
            klik = teks
    return klik


def render_tab(farmer_input):
    """Titik masuk yang dipanggil app.py."""
    try:
        from src.rag.explainer import answer_farmer_question
    except Exception as exc:
        st.error("Modul asisten belum bisa dimuat. Pastikan `pip install -r requirements.txt` sudah dijalankan.")
        st.exception(exc)
        return

    if KUNCI_RIWAYAT not in st.session_state:
        st.session_state[KUNCI_RIWAYAT] = []
    riwayat = st.session_state[KUNCI_RIWAYAT]

    st.markdown(CSS_CHAT, unsafe_allow_html=True)

    with st.container(border=True, key="sec_chat"):
        st.caption(LABEL_SINTETIS)

        # Muat indeks RAG sekali (di-cache); jika gagal, asisten tetap jalan tanpa dokumen
        try:
            with st.spinner("Menyiapkan basis pengetahuan TaniLink..."):
                _siapkan_rag()
        except Exception as exc:
            st.warning(
                "Basis pengetahuan (ChromaDB) belum siap, jawaban mungkin tanpa sumber dokumen. "
                f"Detail: {exc}"
            )

        ctx, status = _bangun_ml_context(farmer_input)
        _info_konteks_ml(ctx, status)

        klik = _pertanyaan_cepat(farmer_input)

        if not riwayat:
            with st.chat_message("assistant"):
                st.markdown(
                    "Halo! Saya Asisten Tani. Tanyakan soal harga jual, syarat buyer, grade, "
                    "kemasan, atau tips pascapanen. Jawaban saya disertai sumber yang bisa Anda periksa."
                )
        for pesan in riwayat:
            _tampilkan_pesan(pesan)

        ketik = st.chat_input("Tulis pertanyaan Anda di sini...", key="chat_input_tani")
        pertanyaan = st.session_state.pop("pending_assistant_question", None) or klik or ketik

        if pertanyaan:
            with st.chat_message("user"):
                st.markdown(pertanyaan)
            with st.chat_message("assistant"):
                with st.spinner("Asisten sedang menyusun jawaban..."):
                    # Riwayat untuk LLM hanya butuh role + content
                    riwayat_llm = [{"role": m["role"], "content": m["content"]} for m in riwayat]
                    hasil = answer_farmer_question(pertanyaan, ctx, riwayat_llm)
            riwayat.append({"role": "user", "content": pertanyaan})
            riwayat.append({
                "role": "assistant",
                "content": hasil["answer"],
                "mode": hasil["mode"],
                "citations": hasil["citations"],
            })
            st.rerun()

        if riwayat and st.button("Reset Percakapan", key="chat_reset"):
            st.session_state[KUNCI_RIWAYAT] = []
            st.rerun()
