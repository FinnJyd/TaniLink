# TaniLink

> **Data sintetis untuk demonstrasi. Bukan data transaksi nyata.**

**Judul Sementara:**  
*Pemanfaatan Retrieval-Augmented Generation dan Machine Learning untuk Pencocokan serta Penjelasan Rekomendasi Pemasok–Pembeli pada Marketplace Pertanian*

**TaniLink** adalah prototipe marketplace pertanian berbasis web (POV utama: **Petani/Pemasok**) untuk menghubungkan pemasok hasil pertanian di desa Jawa Timur langsung dengan buyer potensial, guna meningkatkan transparansi harga serta mutu dan **mengurangi ketergantungan terhadap tengkulak**.

---

## Struktur Proyek

```text
FINPRO/
├── requirements.txt              # Daftar dependensi Python
├── .env.example                  # Template variabel lingkungan (Gemini API)
├── data/
│   ├── raw/                      # 5 dataset sintetis organik mentah (CSV)
│   └── processed/                # Dataset bersih & fitur analitik hasil preprocessing
├── notebooks/
│   └── 01_preprocess.ipynb       # Pipeline cleaning, join, & feature engineering
└── src/
    └── generate_data.py          # Generator dataset sintetis (seed=42)
```

---

## Setup Lingkungan (Untuk Tim)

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
   *(Jika belum ada API key, sistem tetap mendukung fallback lokal berbasis template.)*

4. **Menjalankan ulang generator data & preprocessing (jika diperlukan):**
   ```powershell
   python src/generate_data.py
   ```
   Lalu buka dan jalankan semua sel di `notebooks/01_preprocess.ipynb` dengan kernel `.venv`.

---

## Status Pengembangan Saat Ini
- **Selesai:** Generator dataset sintetis (`src/generate_data.py`) dan pipeline preprocessing (`notebooks/01_preprocess.ipynb`).
- **Berikutnya:** Pelatihan model ML (Regresi Harga Wajar, Clustering Segmen Buyer, Klasifikasi Peluang Deal + *What-If*), RAG ChromaDB + Chatbot Gemini/Fallback, dan antarmuka Streamlit (`app.py`).

