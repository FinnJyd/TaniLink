"""
Modul RAG Retriever untuk TaniLink (Asisten Petani).

Tugas modul ini:
1. Mengindeks 4 dataset bersih di data/processed/ ke ChromaDB (persistent).
2. Mengambil top-k dokumen relevan, diperkaya konteks dari ml_context.

Catatan: tidak ada kode Streamlit (st.*) di sini, sesuai aturan integrasi tim.
Seluruh data berasal dari dataset sintetis untuk demonstrasi.
"""

from pathlib import Path

import chromadb
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data" / "processed"
CHROMA_DIR = ROOT_DIR / "models" / "chroma_db"
COLLECTION_NAME = "tanilink_rag"

NO_NOTE_BUYER = "Tidak ada catatan tambahan dari buyer."
NO_NOTE_FEEDBACK = "Tidak ada catatan umpan balik."


# ---------------------------------------------------------------------------
# Helper kecil
# ---------------------------------------------------------------------------
def _is_empty(value):
    """True jika nilai kosong / NaN / None / string kosong."""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() == ""


def _s(value):
    """Ubah nilai apa pun menjadi string aman ('' jika kosong)."""
    return "" if _is_empty(value) else str(value).strip()


def _num(value, digits=0):
    """Format angka ke teks rapi; kembalikan '' jika tidak valid."""
    if _is_empty(value):
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value).strip()
    return f"{number:,.{digits}f}".replace(",", ".") if digits == 0 else f"{number:.{digits}f}"


def _clean_meta(meta):
    """Pastikan semua metadata bertipe str/int/float/bool (NaN/None -> '')."""
    cleaned = {}
    for key, value in meta.items():
        if isinstance(value, bool):
            cleaned[key] = value
        elif isinstance(value, (int, float)) and not _is_empty(value):
            cleaned[key] = value
        else:
            cleaned[key] = _s(value)
    return cleaned


def _read_csv(name):
    """Baca CSV bersih; kembalikan DataFrame kosong jika file belum ada."""
    path = DATA_DIR / name
    if not path.exists():
        print(f"[RAG] Peringatan: {path} tidak ditemukan, dataset dilewati.")
        return pd.DataFrame()
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# Pembuatan dokumen per dataset
# ---------------------------------------------------------------------------
def _docs_buyer_requests(df):
    docs = []
    for _, r in df.iterrows():
        rid = _s(r.get("request_id"))
        if not rid:
            continue
        teks = (
            f"Buyer {_s(r.get('buyer_name')) or _s(r.get('buyer_id'))} "
            f"({_s(r.get('buyer_type'))}) butuh {_s(r.get('product'))} "
            f"minimal Grade {_s(r.get('min_grade'))} sebanyak {_num(r.get('needed_kg'))} kg "
            f"di {_s(r.get('target_area'))}, harga maksimal Rp {_num(r.get('max_price_per_kg'))}/kg. "
            f"Butuh diantar: {_s(r.get('delivery_required'))}. "
            f"Tempo bayar: {_s(r.get('payment_term_days'))} hari. "
            f"Ketatnya mutu: {_s(r.get('quality_strictness'))}."
        )
        note = _s(r.get("notes"))
        if note and note != NO_NOTE_BUYER:
            teks += f" Catatan buyer: {note}"
        docs.append({
            "id": f"{rid}",
            "text": teks,
            "meta": {
                "source": "buyer_requests_clean.csv",
                "doc_type": "buyer_request",
                "record_id": rid,
                "product": _s(r.get("product")),
                "area": _s(r.get("target_area")),
                "grade": _s(r.get("min_grade")),
                "buyer_type": _s(r.get("buyer_type")),
            },
        })
    return docs


def _docs_interactions(df, requests_df):
    docs = []
    # Join ringan product & target_area dari buyer_requests via request_id
    req_lookup = {}
    if not requests_df.empty and "request_id" in requests_df.columns:
        for _, r in requests_df.iterrows():
            req_lookup[_s(r.get("request_id"))] = (_s(r.get("product")), _s(r.get("target_area")))

    for _, r in df.iterrows():
        note = _s(r.get("feedback_note"))
        if not note or note == NO_NOTE_FEEDBACK:
            continue  # skip noise
        iid = _s(r.get("interaction_id"))
        if not iid:
            continue
        req_id = _s(r.get("request_id"))
        product, area = req_lookup.get(req_id, ("", ""))

        teks = f"Riwayat interaksi {iid} untuk permintaan {req_id}"
        if product:
            teks += f" ({product}" + (f", {area})" if area else ")")
        teks += f". Hasil: {_s(r.get('outcome_status'))}."
        price = _s(r.get("agreed_price_per_kg"))
        if price:
            teks += f" Harga disepakati Rp {_num(price)}/kg."
        rating = _s(r.get("quality_rating"))
        if rating:
            teks += f" Rating mutu: {rating}."
        teks += f" Umpan balik: {note}"

        docs.append({
            "id": iid,
            "text": teks,
            "meta": {
                "source": "interactions_clean.csv",
                "doc_type": "interaction_feedback",
                "record_id": iid,
                "request_id": req_id,
                "outcome_status": _s(r.get("outcome_status")),
                "product": product,
                "area": area,
            },
        })
    return docs


def _docs_commodity_guides(df):
    docs = []
    for _, r in df.iterrows():
        gid = _s(r.get("guide_id"))
        if not gid:
            continue
        teks = (
            f"Panduan {_s(r.get('product'))} Grade {_s(r.get('grade'))}. "
            f"Standar mutu: {_s(r.get('quality_standard')).rstrip('.')}. "
            f"Penanganan: {_s(r.get('handling_note'))}"
        )
        docs.append({
            "id": gid,
            "text": teks,
            "meta": {
                "source": "commodity_guides_clean.csv",
                "doc_type": "commodity_guide",
                "record_id": gid,
                "product": _s(r.get("product")),
                "grade": _s(r.get("grade")),
            },
        })
    return docs


def _docs_suppliers(df):
    docs = []
    for _, r in df.iterrows():
        sid = _s(r.get("supplier_id"))
        if not sid:
            continue
        teks = (
            f"Pemasok {_s(r.get('supplier_name'))} di {_s(r.get('area'))}. "
            f"Kapasitas mingguan {_num(r.get('weekly_capacity_kg'))} kg, "
            f"rating rata-rata {_s(r.get('avg_rating'))}. "
            f"Armada antar: {_s(r.get('can_deliver'))}. "
            f"Cold storage: {_s(r.get('has_cold_storage'))}."
        )
        note = _s(r.get("profile_notes"))
        if note:
            teks += f" Profil: {note}"
        docs.append({
            "id": sid,
            "text": teks,
            "meta": {
                "source": "suppliers_clean.csv",
                "doc_type": "supplier_profile",
                "record_id": sid,
                "area": _s(r.get("area")),
                "supplier_name": _s(r.get("supplier_name")),
            },
        })
    return docs


def build_documents():
    """Bangun semua dokumen RAG dari 4 dataset bersih."""
    requests_df = _read_csv("buyer_requests_clean.csv")
    interactions_df = _read_csv("interactions_clean.csv")
    guides_df = _read_csv("commodity_guides_clean.csv")
    suppliers_df = _read_csv("suppliers_clean.csv")

    docs = []
    docs += _docs_buyer_requests(requests_df)
    docs += _docs_interactions(interactions_df, requests_df)
    docs += _docs_commodity_guides(guides_df)
    docs += _docs_suppliers(suppliers_df)
    return docs


# ---------------------------------------------------------------------------
# ChromaDB: indexing idempotent
# ---------------------------------------------------------------------------
def get_collection(force_rebuild=False, chroma_dir=CHROMA_DIR, embedding_function=None):
    """
    Ambil collection ChromaDB persistent.

    - Jika collection sudah ada dan terisi -> langsung dipakai (tanpa re-index).
    - Jika kosong / belum ada / force_rebuild=True -> indeks ulang dari CSV.
    - embedding_function opsional (default: embedding bawaan ChromaDB).
    """
    Path(chroma_dir).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    kwargs = {"embedding_function": embedding_function} if embedding_function else {}

    if force_rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # collection belum ada, tidak masalah

    collection = client.get_or_create_collection(name=COLLECTION_NAME, **kwargs)
    if collection.count() > 0:
        return collection

    docs = build_documents()
    if not docs:
        print("[RAG] Tidak ada dokumen untuk diindeks (cek data/processed/).")
        return collection

    # Chroma menolak ID ganda; pakai prefix doc_type agar unik antar dataset
    ids = [f"{d['meta']['doc_type']}::{d['id']}" for d in docs]
    batch = 200
    for i in range(0, len(docs), batch):
        collection.add(
            ids=ids[i:i + batch],
            documents=[d["text"] for d in docs[i:i + batch]],
            metadatas=[_clean_meta(d["meta"]) for d in docs[i:i + batch]],
        )
    print(f"[RAG] Selesai mengindeks {len(docs)} dokumen ke {chroma_dir}")
    return collection


# ---------------------------------------------------------------------------
# Retrieval + integrasi ml_context
# ---------------------------------------------------------------------------
def _safe_dict(value):
    return value if isinstance(value, dict) else {}


def extract_ml_keywords(ml_context):
    """
    Ambil kata kunci (komoditas, grade, area) dari ml_context secara defensif.
    ml_context bisa None, {}, atau hanya sebagian hasil ML.
    """
    ctx = _safe_dict(ml_context)
    farmer = _safe_dict(ctx.get("farmer_input"))

    product = _s(farmer.get("product") or ctx.get("product"))
    area = _s(farmer.get("area") or ctx.get("area"))
    grade = _s(farmer.get("grade") or ctx.get("grade"))

    # Segmen buyer (dari ml_segments), jika ada
    segment = ""
    seg = _safe_dict(ctx.get("segment"))
    if seg:
        segment = _s(seg.get("cluster_label"))
    else:
        segment = _s(ctx.get("cluster_label"))

    # Kandidat buyer teratas (dari rank_buyers), ambil request_id
    request_ids = []
    ranking = _safe_dict(ctx.get("ranking"))
    top = (ranking.get("buyers") or ranking.get("top_buyers")
           or ranking.get("ranking") or ctx.get("top_buyers") or [])
    if isinstance(top, list):
        for item in top[:3]:
            if isinstance(item, dict) and not _is_empty(item.get("request_id")):
                request_ids.append(_s(item.get("request_id")))

    return {"product": product, "area": area, "grade": grade,
            "segment": segment, "request_ids": request_ids}


def build_search_query(question, ml_context=None):
    """Perkaya pertanyaan petani dengan komoditas/area/grade dari ml_context."""
    kw = extract_ml_keywords(ml_context)
    extra = [kw["product"], kw["area"]]
    if kw["grade"]:
        extra.append(f"Grade {kw['grade']}")
    extra.append(kw["segment"])
    extra += kw["request_ids"]  # request_id kandidat buyer teratas dari ML
    extra = [e for e in extra if e]
    return f"{_s(question)} {' '.join(extra)}".strip()


def retrieve(question, ml_context=None, k=5, force_rebuild=False, embedding_function=None):
    """
    Ambil top-k dokumen relevan.

    Strategi (longgar agar tidak kosong):
    1. Query diperkaya ml_context, tanpa filter -> top-k semantik.
    2. Jika ada komoditas di ml_context, pastikan minimal sebagian hasil
       sesuai komoditas (filter lunak lewat pencarian kedua, lalu digabung).
    Mengembalikan list dict: id, source, doc_type, snippet, text, metadata, distance.
    """
    collection = get_collection(force_rebuild=force_rebuild, embedding_function=embedding_function)
    total = collection.count()
    if total == 0:
        return []

    query = build_search_query(question, ml_context)
    if not query:
        return []
    n = min(k, total)

    def _query(where=None, n_results=n):
        try:
            return collection.query(query_texts=[query], n_results=min(n_results, total), where=where)
        except Exception as exc:
            print(f"[RAG] Query gagal (where={where}): {exc}")
            return None

    hits = {}

    def _collect(res):
        if not res or not res.get("ids") or not res["ids"][0]:
            return
        for i, cid in enumerate(res["ids"][0]):
            if cid in hits:
                continue
            hits[cid] = {
                "text": res["documents"][0][i],
                "metadata": res["metadatas"][0][i] or {},
                "distance": res["distances"][0][i] if res.get("distances") else None,
            }

    # (1) Pencarian bebas tanpa filter
    _collect(_query())

    # (2) Filter lunak berdasarkan komoditas (hanya menambah, tidak membuang)
    product = extract_ml_keywords(ml_context)["product"]
    if product:
        _collect(_query(where={"product": product}, n_results=max(2, k // 2)))

    # Urutkan berdasarkan jarak (kecil = lebih relevan), ambil k teratas
    ranked = sorted(hits.items(), key=lambda kv: (kv[1]["distance"] is None, kv[1]["distance"] or 0))
    results = []
    for cid, h in ranked[:k]:
        meta = h["metadata"]
        text = h["text"]
        results.append({
            "id": _s(meta.get("record_id")) or cid,
            "source": _s(meta.get("source")),
            "doc_type": _s(meta.get("doc_type")),
            "snippet": text if len(text) <= 240 else text[:237] + "...",
            "text": text,
            "metadata": meta,
            "distance": h["distance"],
        })
    return results


if __name__ == "__main__":
    # Uji cepat: bangun indeks dan tampilkan hasil untuk satu pertanyaan
    col = get_collection(force_rebuild=False)
    print("Jumlah dokumen terindeks:", col.count())
    contoh_ctx = {"farmer_input": {"product": "Cabai Merah Besar", "area": "Kediri", "grade": "B"}}
    for doc in retrieve("Bagaimana cara menjaga mutu cabai saat pengiriman?", contoh_ctx, k=5):
        print(f"[{doc['id']} | {doc['source']}] {doc['snippet']}")
