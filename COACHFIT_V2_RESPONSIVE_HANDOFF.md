# Coach FIT V2: Handoff & Rencana Revisi Tampilan Responsif (Mobile & Desktop)

Dokumen ini adalah panduan eksekusi lengkap untuk sesi baru di proyek **`coachfit_V2`** (salinan dari `fitpulse-ai`). Bacalah seluruh dokumen ini sebelum mengedit kode agar seluruh keputusan desain, arsitektur CSS/Streamlit, dan batasan teknis langsung terpenuhi dengan tepat.

---

## 1. Konteks, Masalah Saat Ini, & Tujuan Utama

- **Produk:** Coach FIT (Flobamora Intelligent Trainer), asisten latihan dan nutrisi lokal Indonesia / NTT berbasis Streamlit.
- **File UI & Konfigurasi Terkait:**
  - `app.py` (tata letak, CSS `<style>`, navigasi 5 menu, dan seluruh komponen Streamlit)
  - `src/charts.py` (3 fungsi grafik Plotly: `buat_grafik_proyeksi_bb`, `buat_grafik_donat_makro`, `buat_grafik_eksplorasi_makanan`)
  - `.streamlit/config.toml` (konfigurasi tema light Cyan-Blue)
  - `requirements.txt` (dependensi runtime lokal & Streamlit Cloud)
  - `DESIGN.md` (rujukan palet, tipografi, dan motif identitas)
- **Masalah Nyata di Perangkat Mobile (hasil uji langsung di browser HP ~360-390px):**
  1. Chrome bagian atas (padding atas + header logo + navigasi + dark KPI strip) memakan ~70% tinggi layar sebelum area chat terlihat.
  2. `st.container(height=420)` menciptakan *nested scroll trap* sehingga area chat hanya terlihat ~1,5 baris di atas `st.chat_input`.
  3. Baris navigasi 5 menu (`st.segmented_control`) berdempetan terlalu sempit tanpa jarak sentuh yang nyaman.
  4. Dark KPI strip (`.fit-strip-grid`) membentuk grid 2+1 yang menyisakan sel kosong di kanan bawah.
  5. Empat tombol *quick prompt* di dalam chat memakai 2 pasang `st.columns(2)`, yang otomatis ditumpuk Streamlit menjadi 4 tombol lebar penuh setinggi ~220px di `< 640px`.
  6. Halaman lain (`Rencana`, `Simulator`, `Katalog`, `Profil`) memakai `st.columns(2/3)` untuk metrik dan tombol mikro sehingga memanjang berlebihan di mobile dan menyisakan celah kosong dari spacer (`sr2.write("")`, `_, col_clr`).
  7. Grafik Plotly pada layar sempit rentan memotong label luar atau tertutup modebar melayang.
  8. Expander `"Mesin AI & API Key Sendiri (Opsional)"` berada di bagian bawah halaman utama `Coach AI`, menambah kepadatan di dekat `st.chat_input`.
- **Prinsip Utama Revisi:**
  - **Pertahankan tampilan Desktop (`> 900px`) yang sudah nyaman dan baik.**
  - Buat tampilan beradaptasi dinamis di **3 tier breakpoint**:
    1. **Mobile (`<= 640px`)**: ringkas, bebas *nested scroll*, navigasi horizontal *swipe*, KPI strip 1 baris, dan target sentuh >= 44px.
    2. **Tablet (`641px - 900px`)**: transisi proporsional (padding, skala font, dan tinggi chat terkontrol).
    3. **Desktop (`> 900px`)**: tata letak lega seperti saat ini.
  - **Jangan ubah logika bisnis atau state aplikasi** pada `src/engine.py`, `src/agent.py`, `src/tools.py`, maupun nama key `st.session_state` yang sudah berjalan.

---

## 2. Arah Desain & Aturan Wajib

Mengacu pada `DESIGN.md`:
- **Design Read:** Mobile-first personal fitness and local Indonesian/NTT nutrition web app for everyday Indonesian exercisers, in a Cyan-Blue athletic utility style anchored by solid Deep Navy live KPI strips on a clean light canvas.
- **Dial:** `ENERGY 2 / RHYTHM 2 / MOTION 1`.
- **Palet Warna (WCAG AA >= 4.5:1 teks normal, >= 3.0:1 teks besar/UI):**
  - Canvas: `#F8FAFC`
  - Card Surface: `#FFFFFF` (border `1px solid #E2E8F0`)
  - Primary Ink & Dark Anchor: `#002258`
  - Secondary Ink: `#475569`
  - Primary Accent: `#0F57A9`
  - Dark-Surface Highlight: `#2DE0D3` (khusus di atas latar `#002258`)
  - Light-Surface Chart Accent: `#006B68` / `#007B77`
  - Donut Secondary Accent: `#03C7C0`
  - Teks sekunder di atas latar gelap `#002258`: `#CBD5E1`
- **Aturan Kualitas Wajib:**
  - Target sentuh minimum `44px x 44px` (`min-height: 44px`) untuk seluruh kontrol interaktif.
  - Dilarang memakai karakter em dash (`—`) di teks UI atau copywriting (gunakan `-`, `,`, atau `:`).
  - Dilarang memakai emoji dekoratif pada elemen UI.
  - Semua teks dinamis di HTML (`unsafe_allow_html=True`) wajib dibungkus `html.escape(...)`.
  - Pertahankan `:focus-visible` (`outline: 2px solid #0F57A9; outline-offset: 2px;`) dan `@media (prefers-reduced-motion: reduce)`.
  - Dilarang memodifikasi CSS/source via script patch eksternal: edit langsung di `app.py`, `src/charts.py`, dan `requirements.txt`.

---

## 3. Prasyarat Dependensi (`requirements.txt` & Streamlit Cloud)

- Saat ini `requirements.txt` berisi:
  ```text
  streamlit>=1.49.0
  pandas>=2.2.0
  plotly>=5.24.0
  google-genai>=1.0.0
  rapidfuzz>=3.9.0
  requests>=2.31.0
  ```
- Revisi ini menggunakan API Streamlit berikut:
  - `st.container(horizontal=True, wrap=True, gap="small", key=...)` dan `horizontal_alignment="right"`
  - `st.container(height=420, key="chat_box")`
  - `st.columns(..., vertical_alignment="bottom")`
  - `st.segmented_control(..., width="stretch", wrap=True)`
- **Tindakan Wajib di `coachfit_V2`:**
  1. Perbarui `requirements.txt` agar minimal memakai `streamlit>=1.50.0` (versi lokal teruji adalah `1.68.0`, sedangkan fitur `st.container(horizontal=...)` baru hadir mulai Streamlit `1.49.0` dan lebih stabil di `>=1.50.0` pada Streamlit Cloud).
  2. Sebelum mulai mengedit kode, verifikasi environment Python di direktori `coachfit_V2` dengan perintah:
     ```powershell
     python -c "import inspect, streamlit as st; print(st.__version__); print(inspect.signature(st.container)); print(inspect.signature(st.columns))"
     ```
     Pastikan parameter `horizontal`, `wrap`, `horizontal_alignment`, `key` pada `st.container` dan `vertical_alignment` pada `st.columns` tersedia.

---

## 4. Rincian Lengkap 10 Paket Kerja (Disetujui User)

Semua item **#1 sampai #9** plus **#10 (pemindahan expander Mesin AI)** wajib dikerjakan sesuai keputusan final berikut.

### #1 [HIGH | R-03]: Hilangkan Nested Scroll Trap di Chat Mobile
- **Lokasi:** `app.py` (sebelumnya baris `910`: `chat_box = st.container(height=420)`) + CSS `<style>`.
- **Target:** Di desktop & tablet, area chat tetap memiliki tinggi terkontrol. Di mobile (`<= 640px`), percakapan mengalir natural mengikuti scroll halaman utama tanpa terjebak kotak scroll kecil ~1,5 baris.
- **Implementasi:**
  - Ubah inisialisasi container chat menjadi:
    ```python
    chat_box = st.container(height=420, key="chat_box")
    ```
  - Di CSS `@media (max-width: 640px)`, override wrapper `.st-key-chat_box` (dan inner scroll container Streamlit bila masih membawa `height`/`overflow` inline):
    ```css
    .st-key-chat_box,
    .st-key-chat_box > div {
        height: auto !important;
        max-height: none !important;
        overflow: visible !important;
        border: none !important;
        padding: 0 !important;
    }
    ```
  - Di desktop/tablet (`> 640px`), biarkan `height=420` (atau atur `max-height: clamp(360px, 52dvh, 460px)` bila perlu) agar perilaku desktop tidak berubah.
  - Pastikan tidak ada elemen baru yang memunculkan nested scroll pada chat di mobile.

### #2 [HIGH | R-03]: Navigasi Mobile: Strip Pill Swipe Horizontal 1 Baris (Pilihan Final User: A)
- **Lokasi:** `app.py` (sebelumnya baris `194-198` dan `753-762`: `st.segmented_control(..., key="top_nav_control", width="stretch", wrap=True)`).
- **Target:**
  - Desktop (`> 640px`): tetap stretched 5 menu dalam satu baris penuh seperti desain awal.
  - Mobile (`<= 640px`): berubah menjadi **strip pill 1 baris yang bisa di-swipe horizontal**.
  - **Syarat UX Eksplisit dari User:** Ujung tab terakhir (`Profil`) harus terlihat **sedikit terpotong** pada layar sempit (~360-390px) sebagai petunjuk visual (*peek affordance*) bahwa navigasi dapat digeser ke samping, tanpa membuat halaman utama (`body`/`.stApp`) meluber secara horizontal.
- **Implementasi:**
  - Bungkus `st.segmented_control` dengan container ber-key:
    ```python
    with st.container(key="top_nav_wrap"):
        pilihan_nav = st.segmented_control(
            "Navigasi Utama",
            options=NAV_PAGES,
            default=st.session_state["active_nav_page"],
            required=True,
            label_visibility="collapsed",
            key="top_nav_control",
            width="stretch",
            wrap=True,
        )
    ```
  - Di CSS `@media (max-width: 640px)`:
    - Atur `.st-key-top_nav_wrap` dan `div[data-testid="stButtonGroup"]` agar scroll horizontal terjadi **hanya di dalam container nav**:
      ```css
      .st-key-top_nav_wrap {
          position: relative;
          max-width: 100%;
          overflow: hidden;
      }
      .st-key-top_nav_wrap [data-testid="stButtonGroup"] {
          display: flex;
          flex-wrap: nowrap !important;
          overflow-x: auto;
          overflow-y: hidden;
          -webkit-overflow-scrolling: touch;
          scrollbar-width: none;
          gap: 6px;
          padding: 2px 16px 4px 2px;
          mask-image: linear-gradient(to right, #000 0%, #000 92%, transparent 100%);
          -webkit-mask-image: linear-gradient(to right, #000 0%, #000 92%, transparent 100%);
      }
      .st-key-top_nav_wrap [data-testid="stButtonGroup"]::-webkit-scrollbar {
          display: none;
      }
      .st-key-top_nav_wrap [data-testid="stButtonGroup"] button {
          flex: 0 0 auto !important;
          width: auto !important;
          min-height: 44px;
          padding: 0.45rem 0.9rem !important;
          font-size: 0.86rem !important;
          white-space: nowrap !important;
          border-radius: 999px !important;
      }
      ```
    - Uji pada lebar **360px** dan **390px**: hitung total lebar 5 pill (`Coach AI`, `Rencana`, `Simulator`, `Katalog`, `Profil`) + `gap: 6px`. Jika di 360px semua 5 pill masih muat penuh atau tab ke-4/ke-5 terpotong terlalu jauh, sesuaikan sedikit `padding` horizontal (mis. `0.85rem` - `1.0rem`) hingga ujung kata `Profil` tepat terlihat sedikit terpotong di tepi kanan sebagai *swipe indicator*.
    - Pastikan `mask-image` tetap menjaga kontras tombol aktif/tidak aktif terbaca jelas.

### #3 [HIGH | R-03]: Header Ringkas & Dark KPI Strip 1 Baris 3 Kolom Tipis di Mobile (Pilihan Final User: A)
- **Lokasi:** `app.py` (sebelumnya baris `56-107`, `181-190`, `738-817`: `.block-container`, `.fit-topbar`, `.fit-dark-strip`, `.fit-strip-grid`).
- **Target:** Mengurangi pemborosan ruang vertikal di bagian atas layar HP secara signifikan agar chat langsung dominan di *above-the-fold*.
- **Implementasi:**
  - Di `@media (max-width: 640px)`:
    - Perkecil `.block-container` `padding-top` dari `3.9rem` menjadi sekitar `1.25rem` sampai `1.6rem` (verifikasi di emulator/browser agar logo tidak tertabrak toolbar kanan atas Streamlit Cloud `Fork / GitHub / menu`).
    - Rapatkan `.fit-topbar` (`margin-bottom: 0.35rem; gap: 0.5rem;`), kecilkan `.fit-brand-logo` menjadi `48px x 24px`, dan gunakan ukuran subjudul kompak (`0.72rem`).
    - Ubah `.fit-dark-strip` menjadi strip 1 baris 3 kolom tipis:
      ```css
      .fit-dark-strip {
          padding: 0.55rem 0.65rem;
          margin: 0.35rem 0 0.55rem 0;
          border-radius: 10px;
      }
      .fit-strip-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 0.45rem;
          align-items: start;
      }
      .fit-strip-grid .fit-cell-label {
          font-size: 0.66rem;
          margin-bottom: 0.1rem;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
      }
      .fit-strip-grid .fit-cell-val,
      .fit-strip-grid .fit-cell-val-accent {
          font-size: 0.84rem;
          line-height: 1.2;
      }
      ```
  - **Syarat UX Eksplisit dari User:** Di `@media (max-width: 640px)`, **sembunyikan baris teks ke-3 (`.fit-strip-grid .fit-cell-sub { display: none; }`)** agar 3 kolom muat dalam 1 baris tipis tanpa teks bertumpuk/wrap berlebihan (detail lengkap sisa protein, lokasi/level, dan persentase air tetap dapat dibuka di expander `Kuota Hari Ini` tepat di bawahnya).
  - Pada tablet & desktop (`> 640px`), `.fit-strip-grid .fit-cell-sub` tetap tampil normal dan `.fit-strip-grid` memakai `grid-template-columns: repeat(3, minmax(0, 1fr))` dengan ukuran lega.
  - Opsional untuk label sangat sempit di kolom 1 (`Fokus Hari Ini`): pastikan `72,0 -> 65,0 kg` atau `Minggu 1 Senin` tetap terbaca dalam maksimal 1-2 baris pendek tanpa memotong angka penting.

### #4 [HIGH | R-03]: Quick Prompts Kompak di Dalam Chat
- **Lokasi:** `app.py` (sebelumnya baris `918-928`: dua pasang `st.columns(2)` di dalam pesan selamat datang Coach AI).
- **Target:** Empat tombol pertanyaan cepat (`QUICK_CHAT_PROMPTS`) tidak lagi menumpuk menjadi 4 tombol lebar penuh setinggi ~220px di mobile, melainkan tersusun rapat sebagai *chip/pill action grid* yang nyaman diklik (>= 44px).
- **Implementasi:**
  - Ganti kedua `st.columns(2)` menjadi satu container horizontal dengan wrapping:
    ```python
    with st.container(horizontal=True, wrap=True, gap="small", key="quick_prompts"):
        for qp_idx, (qp_label, qp_prompt) in enumerate(QUICK_CHAT_PROMPTS):
            if st.button(qp_label, key=f"qp_{qp_idx}"):
                prompt_terpilih = qp_prompt
    ```
  - Di CSS:
    - Beri styling `.st-key-quick_prompts` agar di desktop tampil rapi (misal 2x2 atau flow horizontal natural) dan di mobile (`<= 640px`) tombol tampil ringkas (`min-height: 44px; padding: 0.4rem 0.75rem; font-size: 0.82rem; border-radius: 10px;`) dengan jarak antar tombol cukup agar tidak salah sentuh.

### #5 [HIGH | R-03]: Safe-Area Bawah & Sticky `st.chat_input` Ramping di Mobile
- **Lokasi:** `app.py` CSS `.block-container` & `st.chat_input` (sebelumnya baris `56-61`, `181-186`, `930`).
- **Target:** Konten paling bawah di setiap halaman tetap mudah diakses dan tidak tertutup oleh sticky `st.chat_input`, bottom navigation bar browser HP, atau floating badge Streamlit Cloud.
- **Implementasi:**
  - Pada `@media (max-width: 640px)`:
    - `.block-container`: `padding-bottom: calc(5rem + env(safe-area-inset-bottom));`
    - Rampingkan kontainer bawah Streamlit:
      ```css
      [data-testid="stBottomBlockContainer"] {
          padding-top: 0.35rem !important;
          padding-bottom: calc(0.5rem + env(safe-area-inset-bottom)) !important;
          padding-left: 0.75rem !important;
          padding-right: 0.75rem !important;
      }
      ```

### #6 [HIGH | R-03]: Cegah Over-Stacking Kolom Metrik, Tombol Mikro, & Spacer Kosong di Halaman Lain
- **Lokasi:** `app.py` pada beberapa blok:
  1. Tombol air (`+250 ml`, `+500 ml`, `Reset`) di `Coach AI > Kuota Hari Ini` (sebelumnya baris `848-851`) dan `Rencana > Hari Ini` (sebelumnya baris `1086-1089`).
  2. Tombol `Bersihkan chat` di `Coach AI` (sebelumnya baris `903-907`: `_, col_clr = st.columns([7, 3])`).
  3. Tombol `Reset ke Profil Asli` di `Simulator` (sebelumnya baris `1377-1380`: `sr2.write("")`).
  4. Ringkasan 3 metrik di `Rencana > Hari Ini` (sebelumnya baris `1078-1084`).
  5. Ringkasan 4 metrik detail gerakan di `Katalog > Katalog Gerakan` (sebelumnya baris `1741-1748`).
  6. Ringkasan 6 metrik (BMR, TDEE, Target Kalori, Protein, Karbohidrat, Lemak) & BMI/Status di `Profil` (sebelumnya baris `1777-1828`).
- **Target:** Tidak ada kolom dummy kosong (`_` atau `write("")`) yang menyisakan ruang kosong saat ditumpuk, tombol mikro tetap sebaris di mobile, dan blok metrik statis membentuk grid 2 kolom (mobile) / 3-4 kolom (desktop) agar tidak memanjang ke bawah.
- **Implementasi:**
  - **Baris tombol air:** Ganti `st.columns(3)` dengan `st.container(horizontal=True, wrap=True, gap="small")` + helper fungsi kecil agar tidak menduplikasi kode antara `Coach AI` dan `Rencana`.
  - **Tombol `Bersihkan chat`:** Ganti `_, col_clr = st.columns([7, 3])` dengan:
    ```python
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("Bersihkan chat", key="btn_clear_chat"):
            st.session_state["chat_history"] = [st.session_state["chat_history"][0]]
            st.rerun()
    ```
  - **Tombol `Reset ke Profil Asli` di `Simulator`:** Hapus `sr2.write("")` dan gunakan `sr1, sr2 = st.columns(2, vertical_alignment="bottom")`.
  - **Grid Metrik Statis (`.fit-kpi-grid`):** Buat satu helper Python di `app.py` (mis. `render_kpi_grid(items: list[dict], cols_desktop: int = 3)`) yang merender card grid HTML/CSS bersih menggunakan `html.escape()` pada label, nilai, dan subteks.
    - Di mobile (`<= 640px`): `.fit-kpi-grid` memakai `grid-template-columns: repeat(2, minmax(0, 1fr))` dengan `gap: 0.5rem`, card `background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 0.65rem 0.75rem;`.
    - Di tablet (`641px-900px`) & desktop (`> 900px`): 3 kolom (atau sesuai `cols_desktop`).
    - Terapkan helper ini untuk:
      - `Rencana > Hari Ini` (3 KPI: `Latihan`, `Sisa Kalori`, `Air Putih`)
      - `Katalog > Panduan Teknik Lengkap` (4 KPI: `Kelompok Otot`, `Lokasi & Level`, `Nilai MET`, `Estimasi 15 Menit`)
      - `Profil > Ringkasan Profil Terkini` (6 KPI: `BMR`, `TDEE Harian`, `Target Kalori`, `Protein`, `Karbohidrat`, `Lemak`)

### #7 [HIGH | R-03]: Token CSS `:root`, Tipografi Fluid `clamp()`, & 3 Breakpoint Tier
- **Lokasi:** `app.py` blok `<style>` (sebelumnya baris `46-211`).
- **Target:** Mengganti pendekatan *two-state override* menjadi sistem CSS responsif yang terstruktur untuk **Mobile (`<= 640px`)**, **Tablet (`641px - 900px`)**, dan **Desktop (`> 900px`)**.
- **Implementasi:**
  - Definisikan CSS custom properties di `:root` (`--fit-bg`, `--fit-surface`, `--fit-navy`, `--fit-ink-muted`, `--fit-blue`, `--fit-cyan-dark`, `--fit-cyan-bright`, `--fit-border`, `--fit-radius`, `--fit-title-size`, `--fit-kpi-size`, `--fit-space-x`).
  - Gunakan `clamp()` untuk ukuran huruf utama dan nilai KPI (contoh: `--fit-title-size: clamp(1.02rem, 0.95rem + 0.55vw, 1.25rem);`).
  - Susun media query secara bersih:
    - Base / Desktop (`> 900px`)
    - `@media (max-width: 900px)` (Tablet adjustments: padding `.block-container`, `.fit-hero-grid`, chart spacing)
    - `@media (max-width: 640px)` (Mobile dedicated layout: header, nav pill swipe, dark strip 1x3, `.st-key-chat_box`, `.st-key-quick_prompts`, `.fit-kpi-grid`, safe-area bottom)
    - `@media (prefers-reduced-motion: reduce)`

### #8 [HIGH | R-03]: Optimasi Grafik Plotly untuk Layar Sempit & Nonaktifkan Modebar
- **Lokasi:** `src/charts.py` (baris `33-45`, `79-99`, `150-161`) dan semua pemanggilan `st.plotly_chart(...)` di `app.py` (baris `1488`, `1489`, `1644`, `1652`).
- **Target:** Grafik tetap terbaca jelas di lebar 360px tanpa potongan label persentase donat, tanpa sumbu Y memakan 60% lebar bar chart, dan tanpa modebar Plotly menutupi judul grafik.
- **Implementasi:**
  - Di `buat_grafik_donat_makro` (`src/charts.py`):
    - Ubah `textposition="outside"` menjadi `textposition="inside"` (atau `"auto"`) dengan `insidetextorientation="horizontal"` dan kontras warna teks yang jelas di atas `#0F57A9`, `#03C7C0`, `#002258` (atau tetap `"auto"` dengan margin lebih rapat `margin=dict(l=8, r=8, t=44, b=52)` dan `height=320`). Pastikan persentase tetap terbaca jelas dan memenuhi kontras WCAG.
  - Di `buat_grafik_eksplorasi_makanan` (`src/charts.py`):
    - Buat label ringkas untuk sumbu Y jika nama makanan > 20 karakter (mis. `nama[:18] + "..."`), sambil **tetap menampilkan nama lengkap** pada `customdata` di `hovertemplate` (`<b>%{customdata[3]}</b>`). Pastikan jika ada dua nama terpotong yang sama, gunakan ID unik atau `ticktext`/`tickvals` agar bar Plotly tidak tertukar/tergabung! (Penting: gunakan `y=top10["nama_makanan"]` yang unik sebagai nilai sumbu Y, lalu atur `fig.update_yaxes(tickvals=..., ticktext=...)` untuk tampilan ringkasnya).
    - Perkecil margin kanan agar proporsional (`margin=dict(l=8, r=48, t=44, b=44)`) dan pertahankan `cliponaxis=False`.
  - Di `buat_grafik_proyeksi_bb` (`src/charts.py`):
    - Rapikan margin (`margin=dict(l=10, r=10, t=44, b=36)`) dan posisi legend agar tidak menabrak judul di layar sempit.
  - Di `app.py`:
    - Tambahkan `config={"displayModeBar": False}` pada ke-4 pemanggilan `st.plotly_chart(..., width="stretch", config={"displayModeBar": False})`.

### #9 [HIGH | R-39]: Semantik Heading `<h1>`
- **Lokasi:** `app.py` (sebelumnya baris `744`: `<p class="fit-brand-title">Coach FIT</p>`).
- **Target:** Aplikasi memiliki satu landmark heading utama `<h1>` yang valid untuk aksesibilitas dan pembaca layar tanpa mengubah ukuran maupun tampilan visual brand title.
- **Implementasi:**
  - Ubah menjadi `<h1 class="fit-brand-title">Coach FIT</h1>` dan pastikan `.fit-brand-title` mengatur `margin: 0; font-size: var(--fit-title-size); font-weight: 700; line-height: 1.15;`.

### #10 [Tambahan User]: Pindahkan Expander `"Mesin AI & API Key Sendiri (Opsional)"` ke Bawah Tab `Profil`
- **Lokasi:** `app.py`:
  - Asal: bagian bawah `elif halaman_aktif == "Coach AI":` (sebelumnya baris `960-1045`).
  - Tujuan: bagian paling bawah `elif halaman_aktif == "Profil":` (setelah container `"Edit Data Fisik & Preferensi Latihan"`, setelah baris `1950`).
- **Target:** Halaman `Coach AI` menjadi bersih dan fokus sepenuhnya pada KPI strip, `Kuota Hari Ini`, percakapan chat, dan `st.chat_input`. Pengaturan penyedia AI, model AI, dan BYOK API key berada rapi di bagian bawah menu `Profil`.
- **Implementasi:**
  - Pindahkan seluruh blok berikut dari `Coach AI` ke akhir blok `Profil`:
    - Penentuan `cur_id`, `cur_label`, `prov_tag`
    - `with st.expander("Mesin AI & API Key Sendiri (Opsional)", expanded=False):` beserta pemilihan model (`st.popover`), selectbox `Asal Penyedia API Key`, input API key, tombol `Aktifkan API Key`, dan `Hapus Key Sesi`.
  - **Jangan pindahkan** inisialisasi `active_provider`, `active_key_for_list`, `available_models`, `model_lookup` di top-level script (baris `717-728`), karena `Coach AI` (`jalankan_agen_fitpulse`) tetap membacanya secara global setiap rerun.
  - Periksa seluruh key widget di dalam blok tersebut (`byok_provider_select`, `byok_key_input`, `btn_byok_apply`, `btn_byok_clear`, `btn_byok_reset_def`, `mdl_auto`, `mdl_{m['id']}`) agar tetap unik dan state-nya persisten saat user berpindah antara tab `Profil` dan `Coach AI`.

---

## 5. Urutan Eksekusi yang Disarankan untuk Sesi `coachfit_V2`

1. **Langkah 1 - Cek Environment & Dependensi:**
   - Pastikan berada di direktori `coachfit_V2`.
   - Update `requirements.txt` menjadi `streamlit>=1.50.0` dan verifikasi environment lokal mendukung `st.container(horizontal=True, wrap=True)` dan `vertical_alignment="bottom"`.
2. **Langkah 2 - Refaktor CSS Responsif di `app.py`:**
   - Tambahkan `:root` CSS tokens, `clamp()` typography, dan 3 breakpoint (`> 900px`, `<= 900px`, `<= 640px`).
   - Masukkan aturan `.st-key-top_nav_wrap`, `.fit-dark-strip` & `.fit-strip-grid` (hide `.fit-cell-sub` di `<= 640px`), `.st-key-chat_box`, `.st-key-quick_prompts`, `.fit-kpi-grid`, dan safe-area bottom padding.
3. **Langkah 3 - Refaktor Struktur Layout di `app.py`:**
   - Terapkan `<h1>` (#9), `top_nav_wrap` (#2), `key="chat_box"` (#1), `quick_prompts` (#4), `st.container(horizontal=True)` untuk air & `Bersihkan chat` (#6), `vertical_alignment="bottom"` di Simulator (#6), helper `.fit-kpi-grid` di Rencana/Katalog/Profil (#6), dan pindahkan blok `"Mesin AI & API Key Sendiri (Opsional)"` ke bawah tab `Profil` (#10).
4. **Langkah 4 - Optimasi Grafik di `src/charts.py` & `app.py`:**
   - Perbarui `buat_grafik_donat_makro`, `buat_grafik_eksplorasi_makanan` (gunakan `tickvals`/`ticktext` agar nilai `y` unik tetap aman), dan `buat_grafik_proyeksi_bb`, lalu tambahkan `config={"displayModeBar": False}` di `app.py` (#8).
5. **Langkah 5 - Verifikasi & Delivery Gate (Wajib Dijalankan Sebelum Selesai):**
   - Cek sintaks Python (`python -m py_compile app.py src/charts.py`) dan cek tidak ada em dash (`—`) pada string UI.
   - Jalankan aplikasi dengan `streamlit run app.py` dan verifikasi di 3 ukuran viewport (gunakan browser DevTools / browser subagent):
     - **Mobile (`360x800` dan `390x844`)**
     - **Tablet (`768x1024`)**
     - **Desktop (`1280x800`)**

---

## 6. Checklist Kriteria Selesai (Acceptance Criteria)

Agen di sesi `coachfit_V2` baru boleh menyatakan tugas selesai jika seluruh poin ini terverifikasi:

- [ ] **No Horizontal Overflow:** `document.documentElement.scrollWidth <= window.innerWidth` di 360px, 390px, 768px, dan 1280px pada kelima halaman (`Coach AI`, `Rencana`, `Simulator`, `Katalog`, `Profil`).
- [ ] **Navigasi Mobile (Item #2):** Di `<= 640px`, 5 tab berada dalam 1 baris pill swipe horizontal, target sentuh >= 44px, dan ujung tab terakhir (`Profil`) terlihat sedikit terpotong sebagai *swipe affordance* di layar sempit.
- [ ] **Header & Dark KPI Strip Mobile (Item #3):** Di `<= 640px`, strip tampil 1 baris 3 kolom tipis tanpa sel kosong dan tanpa `.fit-cell-sub` yang menumpuk; detail tetap tersedia di `Kuota Hari Ini`.
- [ ] **Chat Bebas Nested Scroll (Item #1 & #4):** Di mobile, kotak chat mengalir natural bersama scroll halaman dan 4 tombol *quick prompt* tersusun kompak (`min-height: 44px`).
- [ ] **Halaman Coach AI Bersih (Item #10):** Expander `"Mesin AI & API Key Sendiri (Opsional)"` tidak lagi muncul di `Coach AI`, melainkan berfungsi penuh di bagian bawah tab `Profil` (ubah provider/model/key di `Profil` dan pastikan `Coach AI` langsung menggunakannya).
- [ ] **Grid & Tombol Lain (Item #6):** Tombol air (`+250 ml`, `+500 ml`, `Reset`) sejajar rapi di mobile, `Bersihkan chat` rata kanan tanpa kolom kosong, `Reset ke Profil Asli` rata bawah dengan `Intensitas Latihan`, dan KPI statis di `Rencana`, `Katalog`, serta `Profil` tampil dalam grid 2 kolom rapi di mobile.
- [ ] **Grafik Plotly (Item #8):** Donat makro, proyeksi BB, dan Top 10 makanan terbaca jelas di 360px tanpa modebar bertumpuk atau label terpotong.
- [ ] **Desktop Tetap Nyaman:** Tampilan di `1280x800` tetap terjaga proporsional seperti versi awal (`DESIGN.md` terpenuhi).
- [ ] **Aksesibilitas & Kebersihan:** `<h1>` hadir, semua kontrol punya `min-height: 44px` & `:focus-visible`, kontras WCAG AA terjaga, dan `requirements.txt` mencantumkan versi Streamlit yang mendukung seluruh fitur layout.
