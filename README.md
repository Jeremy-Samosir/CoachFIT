# Coach FIT — Flobamora Intelligent Trainer (FitPulse AI)

Aplikasi asisten kebugaran dan nutrisi berbasis Streamlit yang membantu pengguna menghitung kebutuhan kalori & makronutrien, menyusun jadwal latihan 4 minggu, mengeksplorasi data makanan lokal, serta berkonsultasi dengan agen AI.

## Fitur Utama

- **Kalkulator Profil & Nutrisi:** Perhitungan BMI, BMR, TDEE, pembagian makronutrien, serta proyeksi perubahan berat badan.
- **Perencana Latihan 4 Minggu:** Penyusunan jadwal latihan dan rekomendasi gerakan berdasarkan database latihan (`data/exercises_db.json`) yang dapat disesuaikan jika ada halangan/kendala.
- **Database Makanan Lokal:** Pencarian dan eksplorasi informasi nutrisi makanan lokal (`data/makanan_lokal.csv`) beserta visualisasi interaktif menggunakan Plotly.
- **Agen AI Konsultasi (Multi-Provider):** Mendukung Gemini (Google), OpenAI, Claude (Anthropic), dan DeepSeek dengan pemanggilan tool untuk perhitungan dan rekomendasi personal.

## Struktur Proyek

```text
fitpulse-ai/
├── .streamlit/
│   └── config.toml               # Konfigurasi tema Streamlit
├── assets/                       # Logo dan aset visual aplikasi
├── data/
│   ├── exercises_db.json         # Database gerakan latihan
│   └── makanan_lokal.csv         # Database nutrisi makanan lokal
├── notebooks/
│   └── 01_eda_dan_uji_agen.ipynb # Notebook EDA dan pengujian agen
├── src/
│   ├── __init__.py
│   ├── agent.py                  # Orkestrasi agen AI multi-provider
│   ├── charts.py                 # Visualisasi grafik Plotly
│   ├── engine.py                 # Mesin kalkulasi nutrisi & jadwal latihan
│   └── tools.py                  # Definisi tool untuk agen AI
├── app.py                        # Entry point aplikasi Streamlit
└── requirements.txt              # Daftar dependensi Python
```

## Cara Menjalankan di Lokal

1. **Clone repositori dan masuk ke folder proyek:**

   ```bash
   git clone <URL_REPO_GITHUB_KAMU>
   cd fitpulse-ai
   ```

2. **Buat virtual environment dan install dependensi:**

   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Konfigurasi API Key (`.streamlit/secrets.toml`):**

   Buat file `.streamlit/secrets.toml` (file ini sudah ada di `.gitignore` sehingga tidak ikut ter-commit) dan isi API key yang digunakan, misalnya:

   ```toml
   GEMINI_API_KEY = "API_KEY_KAMU_DI_SINI"
   ```

   *(Atau masukkan API key langsung melalui pengaturan di antarmuka aplikasi saat dijalankan.)*

4. **Jalankan aplikasi Streamlit:**

   ```bash
   streamlit run app.py
   ```
