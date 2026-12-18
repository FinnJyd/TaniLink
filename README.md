# TaniLink

> **Data sintetis untuk demonstrasi. Bukan data transaksi nyata.**

**Judul:**  
*Pemanfaatan Retrieval-Augmented Generation dan Machine Learning untuk Pencocokan serta Penjelasan Rekomendasi Pemasok–Pembeli pada Marketplace Pertanian*

**TaniLink** adalah prototipe marketplace pertanian berbasis web (POV utama: **Petani/Pemasok**) untuk menghubungkan pemasok hasil pertanian di desa Jawa Timur langsung dengan buyer B2B potensial, guna meningkatkan transparansi harga serta mutu dan **mengurangi ketergantungan terhadap tengkulak**.

🌐 **Live Demo:** [https://tanilink.streamlit.app/](https://tanilink.streamlit.app/)

---

## Fitur Utama

1. **Beranda:** Ringkasan statistik data sintetis, 6 kategori komoditas (12 komoditas Jawa Timur), contoh penawaran, profil tipe buyer, permintaan buyer terbaru, dan topik cepat Asisten Tani.
2. **Input Hasil Panen:** Formulir spesifikasi panen (komoditas, 11 wilayah Jawa Timur, grade A/B/C, kemasan, volume, harga jual, tanggal siap, kesiapan antar).
3. **Harga Pasar (ML 1 — Regresi Kuantil):** Estimasi rentang harga wajar (`q10`, `q50`, `q90`), evaluasi posisi harga petani (*Di Bawah Pasar*, *Kompetitif*, *Terlalu Mahal*), saran harga buka, perbandingan antarwilayah, serta grafik pergerakan harga pasar.
4. **Profil Pembeli (ML 2 — K-Means & PCA):** Segmentasi 151 buyer ke dalam 6 segmen dengan visualisasi PCA 2D, pencocokan panen petani terhadap segmen, serta strategi pendekatan.
5. **Peluang Transaksi (ML 3 — Random Forest & Simulasi *What-If*):** Peringkat buyer paling potensial beserta faktor pendukung/penghambat dan simulasi perubahan peluang deal berdasarkan penyesuaian harga, pengantaran, tempo pembayaran, dan kemasan.
6. **Asisten Tani (RAG + Gemini AI / Fallback Lokal):** Chatbot yang mengambil konteks dari `5.391` dokumen di `ChromaDB` (`LocalHashingEmbedding` 512 dimensi) dan menyertakan sitasi sumber (`REQ-xxx`, `GUIDE-xxx`, `INT-xxx`, `SUP-xxx`).
7. **Dialog Metodologi & Teknis + Error Handling Global:** Pop-up ringkasan arsitektur/evaluasi model serta dialog pelaporan kendala yang ramah pengguna.

---

## Struktur Proyek

```text
TaniLink/
├── app.py                              # Entrypoint antarmuka Streamlit & navigasi utama
├── requirements.txt                    # Daftar dependensi Python
├── Dataset_Prompt.txt                  # Prompt & aturan generator dataset sintetis
├── .env.example                        # Template variabel lingkungan (Gemini API)
├── .streamlit/
│   └── config.toml                     # Konfigurasi tema tampilan Streamlit
├── data/
│   ├── raw/                            # 8 tabel data sintetis mentah (pola kotor)
│   └── processed/                      # 8 tabel *_clean.csv & ml_interactions_dataset.csv
├── models/
│   ├── ml_price.joblib                 # Artefak model ML1 (Estimasi Harga Wajar)
│   ├── ml_deal.joblib                  # Artefak model ML3 (Prediksi Peluang Deal)
│   └── chroma_db/                      # Vector store lokal ChromaDB (otomatis dibuat)
├── notebooks/
│   ├── preprocess.ipynb                # Pipeline pembersihan data & integrasi dataset
│   └── eda.ipynb                       # Exploratory Data Analysis (EDA) & visualisasi
└── src/
    ├── data/
    │   └── generate_data.py            # Generator dataset sintetis deterministik (SEED=42)
    ├── ml/
    │   ├── ml_price.py                 # Inferensi harga wajar & fallback in-memory (ML1)
    │   ├── ml_segments.py              # Clustering K-Means, PCA 2D, & pelabelan dinamis (ML2)
    │   └── ml_deal.py                  # Prediksi peluang deal & simulasi What-If (ML3)
    ├── rag/
    │   ├── rag_retriever.py            # Indexing & retrieval ChromaDB + LocalHashingEmbedding
    │   └── explainer.py                # Chatbot Asisten Tani (Gemini API + template fallback)
    └── ui/
        ├── tab_harga.py                # Komponen UI halaman Harga Pasar
        ├── tab_deal.py                 # Komponen UI halaman Peluang Transaksi & What-If
        └── tab_chatbot.py              # Komponen UI halaman Asisten Tani
```

---

## Cara Menjalankan Secara Lokal

1. **Buat & aktifkan virtual environment (Windows PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Pasang dependensi:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Siapkan `.env` lokal (opsional untuk Chatbot Gemini API):**
   Salin `.env.example` menjadi `.env` dan isi `GEMINI_API_KEY`.  
   *(Jika API key tidak diisi atau sedang luring, Asisten Tani otomatis menggunakan fallback lokal berbasis template.)*

4. **Jalankan aplikasi Streamlit:**
   ```powershell
   streamlit run app.py
   ```

5. **Menjalankan ulang generator data / preprocessing / model (opsional):**
   ```powershell
   python src/data/generate_data.py
   python src/ml/ml_deal.py
   python src/rag/rag_retriever.py
   ```
   Untuk preprocessing dan EDA, jalankan semua sel di `notebooks/preprocess.ipynb` dan `notebooks/eda.ipynb` menggunakan kernel `.venv`.

